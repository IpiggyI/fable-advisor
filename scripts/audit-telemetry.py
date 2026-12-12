#!/usr/bin/env python3
"""Review delegation telemetry and Claude Code transcripts without modifying them."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
import json
import ntpath
import os
from pathlib import Path
import posixpath
import re
import shlex
from stat import S_ISREG


UNLABELLED = "未标注"
SKILL = "fable-advisor:orchestration"
PLUGIN = "fable-advisor:"
JUDGMENT = re.compile(r"^\s*Unit: .+ who=(self|explorer|worker|advisor) basis=(.*)$")
READONLY = re.compile(
    r"只读|不改动|不修改|排查|诊断|澄清|探查|read[- ]only|investigat|diagnos|clarif", re.I
)
VERDICT = re.compile(r"\b(?:ACCEPT-WITH-REWORK|REJECT|ACCEPT)\b")
OMISSION = re.compile(r"漏|同类|也要改|其他入口|另一侧|另一端")
WINDOWS_PATH = re.compile(r"^(?:[A-Za-z]:[/\\]|\\\\|//)")
COORDINATION = {".scratch", ".memory", ".fable-advisor", ".trellis"}
EXEMPT_PATH = re.compile(r"\\(?:\.claude[^\\]*\\(?:plans|projects\\[^\\]+\\memory)|temp|scratchpad)\\")
EXTENDED_DRIVE = re.compile(r"^\\\\\?\\(?=[a-z]:\\)")
ABSOLUTE_PATH = r"(?:[A-Za-z]:[/\\]|\\\\|/)"
TEXT_PATH = re.compile(
    rf'''(?P<quote>["'`])(?P<quoted>{ABSOLUTE_PATH}[^\r\n]*?)(?P=quote)'''
    rf'''|(?<![A-Za-z0-9_./\\])(?P<bare>{ABSOLUTE_PATH}[^\s"'`<>|,，。；;（）()\]]*)'''
)
SHELL_WORD = r"""(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^\s'"\\<>|&;()])+"""
SHELL_TOKEN = re.compile(rf"(?<!\S)\#[^\n]*|{SHELL_WORD}|<<<|<<-?|>>|>&|&&|\|\||[<>|&;()\n]")
SCRIPT_WRITE = re.compile(
    r"""\bopen\s*\(\s*(?P<open>[^,\n]+),\s*(?:mode\s*=\s*)?["'][wax][^"']*["']"""
    r"""|\b(?P<path>Path\s*\([^\n]*?\))?\.?write_text\s*\("""
    r"""|\bwriteFile(?:Sync)?\s*\(\s*(?P<node>[^,\n]+)"""
)


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def path_module(path):
    return ntpath if WINDOWS_PATH.match(path) else posixpath


def path_key(path):
    module = path_module(path)
    return module.normcase(module.normpath(path))


def project_path(cwd, path):
    if not cwd or not path:
        return None
    module = path_module(cwd)
    if path_module(path) is not module and path_module(path).isabs(path):
        return None
    root = module.abspath(cwd) if module.isabs(cwd) else module.normpath(cwd)
    target = module.normpath(module.join(root, path))
    try:
        relative = module.relpath(target, root)
    except ValueError:
        return None
    first = module.normcase(relative.split(module.sep, 1)[0])
    return target if first not in {".", "..", ".fable-advisor"} else None


def deliverable_path(cwd, path):
    if not cwd or not path:
        return None
    base = ntpath.normpath(EXTENDED_DRIVE.sub("", cwd.replace("/", "\\").casefold()))
    if base.startswith("\\") and not base.startswith("\\\\") and path.startswith("//"):
        path = "/" + path.lstrip("/")
    root = base.rstrip("\\") + "\\"
    normalized = EXTENDED_DRIVE.sub("", path.replace("/", "\\").casefold())
    target = ntpath.normpath(ntpath.join(root, normalized))
    if not target.startswith(root) or target.startswith("\\tmp\\") or EXEMPT_PATH.search(target):
        return None
    first, separator, _ = target[len(root):].partition("\\")
    if separator and first in COORDINATION:
        return None
    module = path_module(cwd)
    return module.normpath(module.join(cwd, path))


def at_least_version(version, minimum):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([^+]+))?(?:\+.+)?", version or "")
    if not match:
        return False
    numbers = tuple(int(part) for part in match.groups()[:3])
    return numbers > minimum or (numbers == minimum and not match[4])


class Output:
    def __init__(self, redact):
        self.redact = redact
        self.aliases = {}
        self.spaced_paths = defaultdict(set)

    def remember(self, value):
        if self.redact and value and any(char.isspace() for char in value):
            self.spaced_paths[value.split()[0]].add(value)

    def path(self, value):
        if not self.redact or not value:
            return value
        self.remember(value)
        return self.aliases.setdefault(path_key(value), f"<路径{len(self.aliases) + 1}>")

    def text(self, value):
        if not self.redact:
            return value

        def replace(match):
            if match["quoted"] is not None:
                return match["quote"] + self.path(match["quoted"]) + match["quote"]
            path = match["bare"].rstrip(".:")
            return self.path(path) + match["bare"][len(path):]

        parts = []
        cursor = 0
        while match := TEXT_PATH.search(value, cursor):
            parts.append(value[cursor:match.start()])
            bare = match["bare"]
            whole = max((path for path in self.spaced_paths.get(bare, ())
                         if value.startswith(path, match.start())), key=len, default=None)
            if whole:
                parts.append(self.path(whole))
                cursor = match.start() + len(whole)
            else:
                parts.append(replace(match))
                cursor = match.end()
        parts.append(value[cursor:])
        return "".join(parts)

    def line(self, value):
        print(self.text(value))

    def evidence(self, ref, detail=""):
        return f"{ref.session or '未关联会话'} {ref.ts or '无时间'} {self.path(str(ref.file))}:{ref.line} {detail}".rstrip()


@dataclass(frozen=True)
class Ref:
    session: str | None
    ts: str | None
    file: Path
    line: int
    part: int = 0
    when: datetime | None = field(init=False, repr=False)

    def __post_init__(self):
        object.__setattr__(self, "when", timestamp(self.ts))


@dataclass
class Session:
    starts: list = field(default_factory=list)
    judgments: list = field(default_factory=list)
    writes: list = field(default_factory=list)
    attachments: list = field(default_factory=list)
    loads: list = field(default_factory=list)
    dispatches: list = field(default_factory=list)
    advisor_dispatched: bool = False
    workers: list = field(default_factory=list)
    verdicts: list = field(default_factory=list)
    prompts: list = field(default_factory=list)
    bash_commands: list = field(default_factory=list)
    hook_denials: list = field(default_factory=list)
    hook_blocks: list = field(default_factory=list)
    last: Ref | None = None


@dataclass(frozen=True)
class Write:
    ref: Ref
    path: str
    cwd: str | None
    lines: int | None


def jsonl(path, out):
    try:
        with path.open(encoding="utf-8") as source:
            for line, raw in enumerate(source, 1):
                if not raw.strip():
                    continue
                try:
                    yield line, json.loads(raw)
                except json.JSONDecodeError:
                    out.line(f"警告：无法读取 JSON 记录 {out.path(str(path))}:{line}")
    except FileNotFoundError:
        return
    except (OSError, UnicodeError) as error:
        out.line(f"警告：无法读取 {out.path(str(path))}（{type(error).__name__}）")


def json_object(path, out):
    try:
        with path.open(encoding="utf-8") as source:
            return json.load(source)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        out.line(f"警告：无法读取 {out.path(str(path))}（{type(error).__name__}）")
        return {}


def blocks(content):
    return content if isinstance(content, list) else ()


def write_tool(block, ref, cwd):
    name = block.get("name")
    if name not in {"Write", "Edit", "MultiEdit", "NotebookEdit"}:
        return None
    args = block.get("input", {})
    path = args.get("file_path") or args.get("notebook_path")
    if not path:
        return None
    if name == "NotebookEdit":
        return Write(ref, path, cwd, None)
    if name == "MultiEdit":
        texts = [edit.get("new_string", "") for edit in args.get("edits", ())]
    else:
        key = {"Write": "content", "Edit": "new_string"}[name]
        texts = [args.get(key, "")]
    return Write(ref, path, cwd, sum(len(text.splitlines()) for text in texts))


def shell_target(word):
    if not word:
        return None
    if not re.fullmatch(r"'[^']*'", word) and re.search(r"[$\x60*?\[\]{}~]", word):
        return None
    words = shlex.split(word)
    return words[0] if len(words) == 1 and words[0] else None


def script_targets(script):
    for match in SCRIPT_WRITE.finditer(script):
        target = match["open"] or match["node"] or (match["path"][5:-1] if match["path"] else "")
        literal = re.fullmatch(r"""(['"])([^'"\\]+)\1""", target.strip())
        yield literal[2] if literal else None


def command_targets(words, following):
    if not words:
        return
    name = posixpath.basename(words[0])
    args = words[1:]
    if name == "tee" or (name in {"sed", "perl"} and any(re.match(r"^-[pn]*i", arg) for arg in args)):
        operands = [arg for arg in args if not arg.startswith("-")]
        if name != "tee" and not any(arg in {"-e", "-f"} for arg in args):
            operands = operands[1:]
        elif name != "tee":
            operands = [arg for index, arg in enumerate(args)
                        if not arg.startswith("-") and (not index or args[index - 1] not in {"-e", "-f"})]
        yield from (shell_target(arg) for arg in operands or [None])
    if not re.fullmatch(r"python(?:\d+(?:\.\d+)?)?|node(?:js)?", name):
        return
    for index, arg in enumerate(args[:-1]):
        if arg in {"-c", "-e", "--eval"}:
            script, = shlex.split(args[index + 1])
            yield from script_targets(script)
            return
    for index, arg in enumerate(args[:-1]):
        if arg in {"<<", "<<-"}:
            delimiter = shell_target(args[index + 1])
            lines = []
            for line in following.splitlines():
                if (line.lstrip("\t") if arg == "<<-" else line) == delimiter:
                    break
                lines.append(line)
            yield from script_targets("\n".join(lines))
            return


def heredoc_length(words, following):
    for index, arg in enumerate(words[:-1]):
        if arg in {"<<", "<<-"}:
            delimiter = shell_target(words[index + 1])
            length = 0
            for line in following.splitlines(keepends=True):
                length += len(line)
                text = line.rstrip("\r\n")
                if (text.lstrip("\t") if arg == "<<-" else text) == delimiter:
                    break
            return length
    return 0


def bash_targets(command):
    words = []
    tokens = list(SHELL_TOKEN.finditer(command))
    body_end = 0
    for index, match in enumerate(tokens):
        token = match[0]
        if match.start() < body_end:
            continue
        if token.startswith("#"):
            continue
        next_token = tokens[index + 1] if index + 1 < len(tokens) else None
        if token.isdecimal() and next_token and next_token[0].startswith((">", "<")) and match.end() == next_token.start():
            continue
        if token in {">", ">>"}:
            following = next_token[0] if next_token else ""
            yield shell_target(following) if re.fullmatch(SHELL_WORD, following) else None
        if token[0] in "|&;()\n":
            following = command[match.end():] if token.startswith("\n") else ""
            yield from command_targets(words, following)
            body_end = match.end() + heredoc_length(words, following)
            words = []
        elif not index or tokens[index - 1][0] not in {">", ">>", ">&", "<"}:
            words.append(token)
    yield from command_targets(words, "")


def read_subagent(path, meta, session_id, session, descriptions, out):
    kind = meta.get("agentType", "")
    if not kind.startswith((PLUGIN + "worker-", PLUGIN + "advisor-")):
        return
    edits = []
    last_text = None
    for line, row in jsonl(path, out):
        if row.get("type") != "assistant":
            continue
        ref = Ref(session_id, row.get("timestamp"), path, line)
        content = blocks((row.get("message") or {}).get("content"))
        if kind.startswith(PLUGIN + "worker-"):
            for block in content:
                if block.get("type") == "tool_use":
                    edit = write_tool(block, ref, row.get("cwd"))
                    if edit:
                        edits.append(edit)
        else:
            texts = [block.get("text", "") for block in content if block.get("type") == "text"]
            if texts:
                last_text = ref, "\n".join(texts)
    if edits:
        session.workers.append(edits)
    if last_text:
        ref, text = last_text
        verdict = VERDICT.search(text)
        if verdict:
            description = descriptions.get(meta.get("toolUseId")) or meta.get("description", "")
            session.verdicts.append((ref, verdict[0], description))


def read_assistant(row, content, record, session, agents, agent_types):
    for position, block in enumerate(blocks(content), 1):
        ref = Ref(record.session, record.ts, record.file, record.line, position)
        kind = block.get("type")
        name = block.get("name")
        if kind == "text":
            for text in block.get("text", "").splitlines():
                match = JUDGMENT.match(text)
                if match:
                    session.judgments.append((ref, text.lstrip(), *match.groups()))
        elif kind == "tool_use":
            args = block.get("input", {})
            edit = write_tool(block, ref, row.get("cwd"))
            if edit:
                session.writes.append(edit)
            if name == "Skill" and args.get("skill") == SKILL:
                session.loads.append(ref)
            elif name == "Agent" and args.get("subagent_type", "").startswith(PLUGIN):
                agent_type = args["subagent_type"]
                agents[block.get("id")] = agent_type, args.get("description")
                session.dispatches.append((ref, plugin_role(agent_type), name))
                if agent_type.startswith(PLUGIN + "advisor-"):
                    session.advisor_dispatched = True
            elif name == "SendMessage" and args.get("to") in agent_types:
                session.dispatches.append((ref, plugin_role(agent_types[args["to"]]), name))
            elif name == "Bash":
                command = args.get("command", "")
                session.bash_commands.append((ref, command, row.get("cwd")))
                if any(runner in command for runner in ("run-codex.mjs", "run-batch.mjs")):
                    session.dispatches.append((ref, None, name))


def read_user(row, content, ref, session, agents, agent_types):
    result = row.get("toolUseResult")
    agent_id = result.get("agentId") if isinstance(result, dict) else None
    if isinstance(content, str):
        if f"<command-name>/{SKILL}</command-name>" in content:
            session.loads.append(ref)
        if not row.get("isMeta") and result is None and "<task-notification>" not in content:
            session.prompts.append((ref, content))
        return
    for block in blocks(content):
        if block.get("type") != "tool_result":
            continue
        if agent_id and block.get("tool_use_id") in agents:
            agent_types[agent_id] = agents[block["tool_use_id"]][0]
        result_text = block.get("content")
        if (row.get("permissionDecision", {}).get("source") == "hook"
                and isinstance(result_text, str) and result_text.startswith("PreToolUse:")):
            session.hook_denials.append(ref)


def read_transcript(path, session, seen, out):
    session_id = path.stem
    agents, agent_types = {}, {}
    for line, row in jsonl(path, out):
        if row.get("isSidechain"):
            continue
        ref = Ref(session_id, row.get("timestamp"), path, line)
        if ref.when and (session.last is None or ref.when >= session.last.when):
            session.last = ref
        kind = row.get("type")
        content = (row.get("message") or {}).get("content", row.get("content"))
        if kind == "assistant":
            read_assistant(row, content, ref, session, agents, agent_types)
        elif kind == "user":
            read_user(row, content, ref, session, agents, agent_types)
        elif kind == "attachment":
            attachment = row.get("attachment", {})
            if attachment.get("type") == "edited_text_file" and attachment.get("filename"):
                session.attachments.append((ref, attachment["filename"]))
        elif kind == "system" and row.get("subtype") == "stop_hook_summary":
            for error in row.get("hookErrors", ()):
                if re.match(r"^\[[^\n]*receipt-gate\.py[^\n]*?\]:\s*RECEIPT GATE:", error):
                    session.hook_blocks.append(ref)
    descriptions = {tool_id: description for tool_id, (_, description) in agents.items()}
    for child in sorted((path.with_suffix("") / "subagents").glob("agent-*.jsonl")):
        if unseen(child, seen):
            meta = json_object(child.with_suffix(".meta.json"), out)
            read_subagent(child, meta, session_id, session, descriptions, out)


def plugin_role(agent_type):
    return agent_type.removeprefix(PLUGIN).split("-", 1)[0]


def unseen(path, seen):
    real = path.resolve()
    if real in seen:
        return False
    seen.add(real)
    return True


def configs(home):
    for config in sorted(home.glob(".claude*")):
        if (config.name == ".claude" or config.name.startswith(".claude-")) and (config / "projects").is_dir():
            yield config


def directory_entries(path):
    try:
        with os.scandir(path) as entries:
            return list(entries)
    except (FileNotFoundError, NotADirectoryError, PermissionError):
        return []


def transcript_is_recent(entry, session_dir, cutoff):
    try:
        info = entry.stat()
        if S_ISREG(info.st_mode) and info.st_mtime >= cutoff:
            return True
        if session_dir is None or not session_dir.is_dir():
            return False
        for child in directory_entries(Path(session_dir.path) / "subagents"):
            info = child.stat()
            if S_ISREG(info.st_mode) and info.st_mtime >= cutoff:
                return True
    except OSError:
        return True
    return False


def candidate_transcripts(projects, active, cutoff):
    project_dirs = sorted(entry.path for entry in directory_entries(projects) if entry.is_dir())
    for project in project_dirs:
        entries = directory_entries(project)
        names = {os.path.normcase(entry.name): entry for entry in entries}
        for entry in sorted(entries, key=lambda entry: os.path.normcase(entry.name)):
            if not os.path.normcase(entry.name).endswith(".jsonl"):
                continue
            path = Path(entry.path)
            session_dir = names.get(os.path.normcase(path.stem))
            if cutoff is None or path.stem in active or transcript_is_recent(entry, session_dir, cutoff):
                yield path


def read_homes(homes, since, out):
    sessions = defaultdict(Session)
    events = defaultdict(list)
    homes = dict.fromkeys(homes)
    seen_logs, seen_projects, seen_transcripts = set(), set(), set()
    days = (datetime.now(timezone.utc).date() - since.date()).days if since else 0
    cutoff = since - timedelta(days=1) if since and since.date() > date.min else since
    active = set()
    cutoff_mtime = cutoff.timestamp() if cutoff else None
    for home in homes:
        for name in ("telemetry", "flags"):
            path = home / ".fable-advisor" / f"{name}.jsonl"
            if unseen(path, seen_logs):
                for line, event in jsonl(path, out):
                    if event.get("v") != 1:
                        continue
                    session_id = event.get("session_id") or event.get("main_session_id")
                    ref = Ref(session_id, event.get("ts"), path, line)
                    if cutoff and recent(ref, cutoff):
                        active.update(event[key] for key in ("session_id", "main_session_id") if event.get(key))
                    out.remember(event.get("cwd"))
                    events[event.get("event")].append((ref, event))
                    if session_id and event.get("event") == "session_start":
                        sessions[session_id].starts.append((ref, event))
    for home in homes:
        for config in configs(home):
            retain = json_object(config / "settings.json", out).get("cleanupPeriodDays", 30)
            if isinstance(retain, int) and retain < days:
                out.line(f"警告：{out.path(str(config))} 的 cleanupPeriodDays 为 {retain} 天，复盘窗口为 {days} 天。")
            projects = config / "projects"
            if not unseen(projects, seen_projects):
                continue
            for path in candidate_transcripts(projects, active, cutoff_mtime):
                if unseen(path, seen_transcripts):
                    read_transcript(path, sessions[path.stem], seen_transcripts, out)
    if out.redact:
        for session in sessions.values():
            for edit in session.writes + [edit for worker in session.workers for edit in worker]:
                out.remember(edit.cwd)
                out.remember(edit.path)
            for _, path in session.attachments:
                out.remember(path)
    return sessions, events


def time_order(item):
    ref = item[0]
    return ref.when or datetime.min.replace(tzinfo=timezone.utc), ref.line, ref.part


def recent(ref, since):
    return since is None or (ref.when is not None and ref.when >= since)


def qualifying_starts(session, injected=False):
    return [
        (ref, event) for ref, event in session.starts
        if at_least_version(event.get("plugin_version"), (7, 0, 0))
        and (not injected or event.get("card") == "injected")
    ]


def write_paths(writes, out, fallback_cwd, resolve=project_path):
    paths = {}
    for edit in writes:
        path = resolve(edit.cwd or fallback_cwd, edit.path)
        if path:
            paths.setdefault(path_key(path), (edit.ref, out.path(path)))
    return [out.evidence(ref, path) for ref, path in paths.values()]


def review_judgments(session, counts, since, out):
    if not qualifying_starts(session, injected=True):
        return
    cwd = max(session.starts, key=time_order)[1].get("cwd")
    if not session.judgments:
        edits = [edit for edit in session.writes if recent(edit.ref, since)]
        evidence = write_paths(edits, out, cwd)
        if evidence:
            evidence.extend(out.evidence(ref, f"附件候选 {out.path(path)}")
                            for ref, path in session.attachments if recent(ref, since))
            counts["0038-1"].append(evidence)
    for index, (ref, text, role, basis) in enumerate(session.judgments):
        if role != "self" or not recent(ref, since):
            continue
        following = session.judgments[index + 1][0] if index + 1 < len(session.judgments) else None
        edits = [edit for edit in session.writes if (edit.ref.line, edit.ref.part) > (ref.line, ref.part)
                 and (following is None or (edit.ref.line, edit.ref.part) < (following.line, following.part))]
        counts["0038-2"].append([out.evidence(ref, f"{text}（依据原文 {basis}）"), *write_paths(edits, out, cwd, resolve=lambda _, path: path)])


def review_workers(session, counts, since, out):
    if not qualifying_starts(session):
        return
    if not session.dispatches:
        loads = [out.evidence(ref) for ref in session.loads if recent(ref, since)]
        if loads:
            counts["0038-3"].append(loads)
    for edits in session.workers:
        lines = sum(edit.lines or 0 for edit in edits)
        paths = {path_key(edit.path) for edit in edits}
        if len(paths) != 1 or lines > 34 or not any(recent(edit.ref, since) for edit in edits):
            continue
        unknown = any(edit.lines is None for edit in edits)
        detail = "NotebookEdit 的写入行数待定" if unknown else f"写入 {lines} 行"
        key = "NotebookEdit" if unknown else "0038-4"
        counts[key].append([
            out.evidence(edits[0].ref, f"{out.path(edits[0].path)}，{detail}"),
            *(out.evidence(edit.ref) for edit in edits[1:]),
        ])


def review_verdicts(session, counts, since, out):
    rejected = [item for item in sorted(session.verdicts, key=time_order)
                if item[1] != "ACCEPT" and recent(item[0], since)]
    if len(rejected) >= 2:
        evidence = [out.evidence(ref, f"{verdict} {description}") for ref, verdict, description in rejected]
        last = rejected[-1][0].when
        after = next(((ref, prompt) for ref, prompt in sorted(session.prompts, key=time_order)
                      if last and ref.when and ref.when > last), None)
        evidence.append(out.evidence(after[0], f"随后首条输入 {after[1]}") if after else "未找到随后输入")
        counts["0039-1"].append(evidence)
    for ref, prompt in session.prompts:
        if recent(ref, since) and OMISSION.search(prompt):
            counts["0039-4"].append([out.evidence(ref, prompt)])


def review_writes(session, counts, since, out):
    cwd = max(session.starts, key=time_order)[1].get("cwd") if session.starts else None
    eligible = any(at_least_version(event.get("plugin_version"), (7, 1, 0)) for _, event in session.starts)
    advisor_receipt = any(role == "advisor" and source == "runner_receipt"
                          for _, role, source in session.dispatches)
    if eligible and not (session.advisor_dispatched or advisor_receipt):
        edits = [edit for edit in session.writes if recent(edit.ref, since)]
        paths = write_paths(edits, out, cwd, deliverable_path)
        if paths:
            counts["0045-7"].append(paths)
    bash = []
    for ref, command, command_cwd in session.bash_commands:
        if not recent(ref, since):
            continue
        targets = dict.fromkeys(bash_targets(command))
        details = []
        for target in targets:
            if target is None:
                details.append("目标未解析")
            elif target != "/dev/null":
                path = deliverable_path(command_cwd or cwd, target)
                if path:
                    details.append(out.path(path))
        if details:
            bash.append(out.evidence(ref, "，".join(details)))
    if bash:
        counts["Bash"].append(bash)


def review_edit_gates(sessions, rows, reviews, plans, out):
    by_session = defaultdict(list)
    for ref, event in rows:
        counts = reviews[session_plan(sessions.get(ref.session), plans)]
        if event.get("false_positive") is True:
            counts["0045-8"].append([out.evidence(ref)])
        if event.get("decision") == "allow_after_deny" and event.get("reason_code") is not None:
            if event.get("false_positive") is not True:
                counts["0045-2"].append([out.evidence(ref, event["reason_code"])])
        if ref.session:
            by_session[ref.session].append((ref, event))
    for session_id, events in by_session.items():
        session = sessions.get(session_id)
        if session:
            counts = reviews[session_plan(session, plans)]
            counts["edit_gate 转化"].extend(converted_denials(events, session.judgments))


def converted_denials(events, judgments):
    timeline = [(ref, event.get("decision"), event.get("reason_code")) for ref, event in events if ref.when]
    timeline.extend((ref, "judgment", None) for ref, _, _, basis in judgments
                    if ref.when and not READONLY.search(basis))
    denial, judgment, failed = None, False, False
    for ref, decision, reason in sorted(timeline, key=lambda item: (
        item[0].when, item[1] == "judgment", item[0].line, item[0].part
    )):
        if decision == "deny":
            if judgment and not failed:
                yield denial
            denial, judgment, failed = ref, False, False
        elif denial:
            if decision == "judgment" and ref.when > denial.when:
                judgment = True
            elif decision == "allow_after_deny" and reason is not None:
                failed = True
    if judgment and not failed:
        yield denial


def flag_evidence(ref, flag, session, out):
    detail = f"{flag.get('note', '')}（工作目录 {out.path(flag.get('cwd'))}，契约 {flag.get('last_spec_hash')}）"
    evidence = [out.evidence(ref, detail)]
    if not ref.session:
        return evidence
    judgments = sorted(session.judgments, key=time_order)
    for label, candidates in (("此前", reversed(judgments)), ("此后", iter(judgments))):
        for point, text, _, _ in candidates:
            if point.when and ref.when and (point.when < ref.when if label == "此前" else point.when > ref.when):
                evidence.append(f"{label} {out.evidence(point, text)}")
                break
        else:
            evidence.append(f"{label}无判断行")
    return evidence


def overlapping_receipts(receipts):
    by_cwd = defaultdict(list)
    for ref, event in receipts:
        start = timestamp(event.get("started_at"))
        end = timestamp(event.get("finished_at"))
        if event.get("cwd") and start and end and start < end:
            by_cwd[event["cwd"]].append((start, end, ref, event))
    for workdir in by_cwd.values():
        active = []
        for start, end, ref, event in sorted(workdir, key=lambda item: item[0]):
            continuing = [item for item in active if item[0] > start]
            if len(active) >= 2 and len(continuing) < len(active):
                yield active
            active = [*continuing, (end, ref, event)]
        if len(active) >= 2:
            yield active


CONDITIONS = {
    "0038-1": "写文件但无判断行（经 Bash 的改动会漏算，协调件由人工剔除）",
    "0038-2": "需人工判定：自行执行的判断行",
    "0038-3": "加载编排技能但零派发",
    "0038-4": "只写一个文件且不超过 34 行的 Claude 车道 worker（经 Bash 的改动会漏算）",
    "0038-5": "需人工判定：同一工作区的重叠回执与打点",
    "0038-6": "需人工判定：判断卡字符数（脚本不计算）",
    "0038-7": "需人工判定：SessionStart 的入口取值",
    "0038-8": "需人工判定：各套餐每会话的派发与执行率",
    "0039-1": "需人工判定：同一会话至少两次未接受的裁决",
    "0039-2": "需人工判定：建议项回执与打点",
    "0039-3": "需人工判定：未被检查拦下的文字规则违反（打点）",
    "0039-4": "需人工判定：同类遗漏输入与打点",
    "0045-2": "被拒后仍未补判断行就再次写入",
    "0045-4": "agy 触发写入检测",
    "0045-5": "agy 账号风控",
    "0045-7": "需人工判定：主线程改了交付物且无插件 advisor 派发或回执",
    "0045-8": "edit_gate 误拒",
    "Bash": "改码抽检（需人工判定）",
}


def session_plan(session, plans):
    if session and session.starts:
        return plans.get(max(session.starts, key=time_order)[1].get("config_dir"), UNLABELLED)
    return UNLABELLED


def add_receipts(sessions, events):
    for event_name in ("runner_receipt", "batch_receipt"):
        for ref, event in events[event_name]:
            if not ref.session:
                continue
            session = sessions[ref.session]
            session.dispatches.append((ref, event.get("role"), event_name))
            if event_name == "runner_receipt" and event.get("role") == "advisor" and event.get("verdict"):
                session.verdicts.append((ref, event["verdict"], event.get("spec_hash") or ""))


def dispatch_evidence(session, since, out):
    dispatches = [item for item in sorted(session.dispatches, key=time_order) if recent(item[0], since)]
    roles = Counter(role for _, role, _ in dispatches)
    anchors = [ref for ref, _, _ in dispatches]
    if session.last and recent(session.last, since):
        anchors.append(session.last)
    anchors.extend(ref for ref, _ in session.starts if recent(ref, since))
    if not anchors:
        return None
    return [
        out.evidence(anchors[0], f"explorer={roles['explorer']} worker={roles['worker']} 未记录角色的派发证据={roles[None]}"),
        *(out.evidence(ref, f"{source} {role or '未记录角色'}") for ref, role, source in dispatches),
    ]


def collect_reviews(sessions, events, plans, since, out):
    add_receipts(sessions, events)
    reviews = defaultdict(lambda: defaultdict(list))
    for session in sessions.values():
        counts = reviews[session_plan(session, plans)]
        review_judgments(session, counts, since, out)
        review_workers(session, counts, since, out)
        review_verdicts(session, counts, since, out)
        review_writes(session, counts, since, out)
        dispatch = dispatch_evidence(session, since, out)
        if dispatch:
            counts["0038-8"].append(dispatch)

    for ref, flag in events["flag"]:
        if recent(ref, since):
            session = sessions.get(ref.session) or Session()
            counts = reviews[session_plan(session, plans)]
            evidence = flag_evidence(ref, flag, session, out)
            for key in ("0038-5", "0039-2", "0039-3", "0039-4", "打点"):
                counts[key].append(evidence)

    receipts = [(ref, event) for ref, event in events["runner_receipt"] if recent(ref, since)]
    for group in overlapping_receipts(receipts):
        evidence = [out.evidence(ref, f"{out.path(event['cwd'])} {event.get('spec_hash')} "
                                     f"{event['started_at']} 至 {event['finished_at']}")
                    for _, ref, event in group]
        for plan in {session_plan(sessions.get(ref.session), plans) for _, ref, _ in group}:
            reviews[plan]["0038-5"].append(evidence)
    for ref, event in receipts:
        if event.get("role") == "advisor" and (event.get("suggestion_count") or 0) > 0:
            reviews[session_plan(sessions.get(ref.session), plans)]["0039-2"].append([
                out.evidence(ref, f"契约 {event.get('spec_hash')}，建议 {event['suggestion_count']} 条")
            ])
        if event.get("lane") == "agy":
            counts = reviews[session_plan(sessions.get(ref.session), plans)]
            error = event.get("error_class")
            if error == "unexpected_diff":
                counts["0045-4"].append([out.evidence(ref, f"契约 {event.get('spec_hash')}，error_class={error}")])
            if error == "account_blocked":
                counts["0045-5"].append([out.evidence(ref, f"契约 {event.get('spec_hash')}")])
    review_edit_gates(sessions, ((ref, event) for ref, event in events["edit_gate"] if recent(ref, since)),
                      reviews, plans, out)
    return reviews


def events_by_plan(sessions, events, plans, since):
    grouped = defaultdict(lambda: defaultdict(list))
    for kind, rows in events.items():
        for ref, event in rows:
            if recent(ref, since):
                grouped[session_plan(sessions.get(ref.session), plans)][kind].append((ref, event))
    for session in sessions.values():
        scoped = grouped[session_plan(session, plans)]
        for label, refs in (("会话记录中的钩子拒绝", session.hook_denials),
                            ("会话记录中的回执门拦截", session.hook_blocks)):
            scoped[label].extend((ref, {}) for ref in refs if recent(ref, since))
    return grouped


def distribution(out, title, rows, field):
    buckets = defaultdict(list)
    for ref, event in rows:
        buckets[event.get(field)].append(ref)
    out.line(f"{title}：{sum(map(len, buckets.values()))}")
    for value, refs in sorted(buckets.items(), key=lambda item: str(item[0])):
        out.line(f"  {value if value is not None else 'null'}：{len(refs)}")
        for ref in refs:
            out.line(f"    {out.evidence(ref)}")


def print_lane_summary(counts, events, out):
    denials = [(ref, event) for ref, event in events["edit_gate"] if event.get("decision") == "deny"]
    allowed = sum(event.get("decision") == "allow_after_deny" for _, event in events["edit_gate"])
    out.line(f"edit_gate deny 次数：{len(denials)}")
    out.line(f"edit_gate allow_after_deny 次数：{allowed}")
    distribution(out, "edit_gate deny reason_code 分布", denials, "reason_code")
    converted = len(counts["edit_gate 转化"])
    rate = f"{converted / len(denials):.1%}（{converted}/{len(denials)}）" if denials else "无拒绝记录"
    out.line(f"edit_gate 被拒后转化率：{rate}")
    agy = [(ref, event) for ref, event in events["runner_receipt"] if event.get("lane") == "agy"]
    out.line(f"agy 派发次数：{len(agy)}")
    distribution(out, "agy error_class 分布", agy, "error_class")


def print_review(plan, counts, events, out):
    out.line(f"\n套餐 {plan}")
    for key, title in CONDITIONS.items():
        evidence = counts[key]
        count = "未计算" if key == "0038-6" else len(events["session_start"]) if key == "0038-7" else len(evidence)
        out.line(f"{key} {title}：{count}")
        if key == "0038-7":
            distribution(out, "入口分布", events["session_start"], "entrypoint")
        if key == "0038-4":
            for pending in counts["NotebookEdit"]:
                out.line("  需人工判定：" + "\n     ".join(pending))
        for index, group in enumerate(evidence, 1):
            out.line(f"  {index}. " + "\n     ".join(group))
    denials = [(ref, event) for ref, event in events["route_gate"] if event.get("decision") == "deny"]
    distribution(out, "route_gate 拒绝原因分布", denials, "reason")
    distribution(out, "runner_receipt error_class 分布", events["runner_receipt"], "error_class")
    print_lane_summary(counts, events, out)
    blocks = [ref for ref, event in events["receipt_gate"] if event.get("decision") == "block"]
    out.line(f"receipt_gate 拦截次数：{len(blocks)}")
    for ref in blocks:
        out.line(f"  {out.evidence(ref)}")
    for title in ("会话记录中的钩子拒绝", "会话记录中的回执门拦截"):
        out.line(f"{title}：{len(events[title])}")
        for ref, _ in events[title]:
            out.line(f"  {out.evidence(ref)}")
    out.line(f"打点清单：{len(counts['打点'])}")
    for evidence in counts["打点"]:
        out.line("  " + "\n  ".join(evidence))


def since_date(value):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return datetime.combine(parsed, time.min, tzinfo=timezone.utc)
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("日期格式须为 YYYY-MM-DD")


def plan_mapping(value):
    config, separator, plan = value.partition("=")
    if not separator or not config or not plan:
        raise argparse.ArgumentTypeError("套餐格式须为 配置目录名=套餐")
    return config, plan


def main():
    parser = argparse.ArgumentParser(description="复盘委派台账、打点与 Claude Code 会话记录。")
    parser.add_argument("--home", metavar="目录", action="append", type=Path, help="家目录，可重复，默认使用当前家目录")
    parser.add_argument("--since", metavar="YYYY-MM-DD", type=since_date, help="起始日期，包含该日零点（UTC）")
    parser.add_argument("--plan", metavar="配置目录名=套餐", action="append", type=plan_mapping, default=[], help="套餐映射，可重复")
    parser.add_argument("--redact", action="store_true", help="将路径换成稳定别名")
    args = parser.parse_args()
    plans = dict(args.plan)
    out = Output(args.redact)
    homes = [home.expanduser().absolute() for home in args.home or [Path.home()]]
    sessions, events = read_homes(homes, args.since, out)
    reviews = collect_reviews(sessions, events, plans, args.since, out)
    grouped = events_by_plan(sessions, events, plans, args.since)
    for plan in sorted(reviews.keys() | grouped.keys() | set(plans.values()) | {UNLABELLED}):
        print_review(plan, reviews[plan], grouped[plan], out)


if __name__ == "__main__":
    main()
