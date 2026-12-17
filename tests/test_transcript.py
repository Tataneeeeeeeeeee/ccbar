"""What the session's transcript says: Claude's task list, the tool it runs, the subagents at work, the
compactions; read a few new lines at a time."""
import json
import os
import unittest

from .helpers import ccbar, isolated, plain, render


def assistant(*blocks):
    return {"type": "assistant", "message": {"role": "assistant", "content": list(blocks)}}


def tool_use(name, use_id, **args):
    return {"type": "tool_use", "id": use_id, "name": name, "input": args}


def result(use_id, extra=None):
    line = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use_id,
                                                                      "content": "ok"}]}}
    if extra is not None:
        line["toolUseResult"] = extra
    return line


def prompt(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


TURN_END = {"type": "system", "subtype": "turn_duration", "durationMs": 1000}


class Transcript(unittest.TestCase):
    def setUp(self):
        self.ctx = isolated()
        self.tmp = self.ctx.__enter__()
        self.path = os.path.join(self.tmp, "session.jsonl")
        open(self.path, "w").close()

    def tearDown(self):
        self.ctx.__exit__(None, None, None)

    def write(self, *lines, raw=""):
        with open(self.path, "a", encoding="utf-8") as f:
            for line in lines:
                f.write(json.dumps(line) + "\n")
            f.write(raw)

    def state(self):
        return ccbar.read_transcript(self.path)

    def row(self, item, width=200):
        data = {"transcript_path": self.path, "session_id": "s"}
        return plain(render({"lines": [ccbar.make_line([item])]}, width, data)).strip("\n").strip(ccbar.BLANK)

    def test_no_transcript(self):
        self.assertIsNone(ccbar.read_transcript(os.path.join(self.tmp, "none.jsonl")))
        self.assertEqual(plain(render({"lines": [ccbar.make_line([{"type": "tasks"}, {"type": "activity"}])]}, 80,
                                      {"session_id": "s"})).strip(ccbar.BLANK + "\n"), "")

    def test_todo_list(self):
        todos = [{"content": "Read", "activeForm": "Reading", "status": "completed"},
                 {"content": "Test", "activeForm": "Running the tests", "status": "in_progress"},
                 {"content": "Docs", "activeForm": "Writing docs", "status": "pending"}]
        self.write(assistant(tool_use("TodoWrite", "t1", todos=todos)))
        self.assertEqual(self.row({"type": "tasks"}), "✓ 1/3 Running the tests")
        self.assertEqual(self.row({"type": "tasks", "current": False, "width": 6}), "▰▰▱▱▱▱ ✓ 1/3")
        self.assertEqual(self.row({"type": "tasks"}, width=8), "✓ 1/3")  # its shorter form, then compact
        for t in todos:
            t["status"] = "completed"
        self.write(assistant(tool_use("TodoWrite", "t2", todos=todos)))
        self.assertEqual(self.row({"type": "tasks"}), "")  # all done: hidden, unless asked
        self.assertEqual(self.row({"type": "tasks", "done": True}), "✓ 3/3")

    def test_task_tools(self):
        self.write(assistant(tool_use("TaskCreate", "c1", subject="Parse", activeForm="Parsing")),
                   result("c1", {"task": {"id": "1"}}),
                   assistant(tool_use("TaskCreate", "c2", subject="Render", activeForm="Rendering")),
                   result("c2", {"task": {"id": "2"}}),
                   assistant(tool_use("TaskUpdate", "u1", taskId="1", status="completed")),
                   assistant(tool_use("TaskUpdate", "u2", taskId="2", status="in_progress")))
        self.assertEqual(self.row({"type": "tasks"}), "✓ 1/2 Rendering")
        self.write(assistant(tool_use("TaskUpdate", "u3", taskId="2", status="deleted")))
        self.assertEqual(self.row({"type": "tasks", "done": True}), "✓ 1/1")

    def test_activity(self):
        self.write(prompt("fix it"), assistant(tool_use("Edit", "e1", file_path="/w/src/render.py")))
        self.assertEqual(self.row({"type": "activity"}), "▸ Edit render.py")
        self.write(result("e1"))
        self.assertEqual(self.row({"type": "activity"}), "Edit render.py")  # done: between two tools
        self.write(assistant(tool_use("Bash", "b1", command="pytest -q\nsecond line")))
        self.assertEqual(self.row({"type": "activity", "calls": True}), "▸ Bash pytest -q 2 calls")
        self.assertEqual(self.row({"type": "activity", "target": False}), "▸ Bash")
        self.write(result("b1"), TURN_END)
        self.assertEqual(self.row({"type": "activity"}), "")  # the turn is over
        self.assertEqual(self.row({"type": "activity", "calls": True}), "2 calls")
        self.write(prompt("again"), assistant(tool_use("mcp__github__create_pr", "m1", title="x")))
        self.assertEqual(self.row({"type": "activity"}), "▸ create_pr")

    def test_no_escape_sequences_from_a_command(self):
        self.write(assistant(tool_use("Bash", "b1", command="printf '\x1b[31mred\x1b[0m'")))
        out = self.row({"type": "activity"})
        self.assertNotIn("\x1b", out)
        self.assertIn("printf", out)

    def test_subagents(self):
        self.write(assistant(tool_use("Agent", "a1", description="review auth", subagent_type="reviewer"),
                             tool_use("Agent", "a2", description="search docs", run_in_background=True)))
        self.assertEqual(self.row({"type": "subagents"}), "◇ 2 agents")
        self.write(result("a1"),  # the first is done, the second goes on in the background
                   result("a2", {"isAsync": True, "status": "async_launched", "agentId": "bg7"}))
        self.assertEqual(self.row({"type": "subagents", "descriptions": True}), "◇ search docs")
        self.write(prompt("<task-notification><task-id>bg7</task-id><status>completed</status>"
                          "</task-notification>"))
        self.assertEqual(self.row({"type": "subagents"}), "")

    def test_a_notice_in_the_queue(self):
        self.write(assistant(tool_use("Agent", "a1", description="x", run_in_background=True)),
                   result("a1", {"isAsync": True, "status": "async_launched", "agentId": "bg1"}),
                   {"type": "queue-operation", "operation": "enqueue",
                    "content": "<task-notification><task-id>bg1</task-id><status>killed</status></task-notification>"})
        self.assertEqual(self.state()["agents"], {})

    def test_compactions(self):
        self.write({"type": "system", "subtype": "compact_boundary", "timestamp": "2026-12-02T13:30:00.000Z",
                    "compactMetadata": {"trigger": "auto", "preTokens": 160000}})
        self.assertEqual(self.row({"type": "compacts"}), "⟲ 1 compaction")
        self.assertEqual(self.row({"type": "compacts", "since": True}), "⟲ 1 compaction (30m ago)")
        self.write({"type": "system", "subtype": "compact_boundary", "timestamp": "2026-12-02T13:50:00.000Z"})
        self.assertEqual(self.row({"type": "compacts"}, width=4), "⟲2")

    def test_reads_on_from_where_it_stopped(self):
        self.write(assistant(tool_use("Read", "r1", file_path="/a.py")))
        self.assertEqual(self.state()["calls"], 1)
        with open(ccbar.TRANSCRIPTS, encoding="utf-8") as f:
            offset = json.load(f)[self.path]["offset"]
        self.assertEqual(offset, os.path.getsize(self.path))
        # a line still being written waits; the lines before it count once
        self.write(assistant(tool_use("Read", "r2", file_path="/b.py")), raw='{"type": "assist')
        self.assertEqual(self.state()["calls"], 2)
        self.assertEqual(self.state()["calls"], 2)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write('ant", "message": {"content": [{"type": "tool_use", "id": "r3", "name": "Read", "input": {}}]}}\n')
        self.assertEqual(self.state()["calls"], 3)

    def test_a_transcript_replaced_is_read_again(self):
        self.write(*[assistant(tool_use("Read", f"r{k}", file_path="/a.py")) for k in range(5)])
        self.assertEqual(self.state()["calls"], 5)
        with open(self.path, "w", encoding="utf-8") as f:  # shorter than what was read
            f.write(json.dumps(assistant(tool_use("Read", "x", file_path="/a.py"))) + "\n")
        self.assertEqual(self.state()["calls"], 1)

    def test_bad_lines_are_skipped(self):
        self.write(raw='not json\n{"type": "user", "message": 3}\n[1, 2]\n')
        self.write(assistant(tool_use("Grep", "g1", pattern="TODO")))
        self.assertEqual(self.row({"type": "activity"}), "▸ Grep TODO")

    def test_a_subagent_s_own_lines_are_not_the_session_s(self):
        line = assistant(tool_use("Write", "w1", file_path="/x.py"))
        line["isSidechain"] = True
        self.write(line)
        self.assertEqual(self.state()["calls"], 0)

    def test_keeps_a_few_transcripts(self):
        for k in range(ccbar.TRANSCRIPTS_KEPT + 3):
            path = os.path.join(self.tmp, f"s{k}.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps(assistant(tool_use("Read", "r", file_path="/a.py"))) + "\n")
            ccbar.read_transcript(path)
        with open(ccbar.TRANSCRIPTS, encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)), ccbar.TRANSCRIPTS_KEPT)

    def test_sample(self):
        row = plain(render({"lines": [ccbar.make_line([{"type": "tasks"}, {"type": "activity"},
                                                        {"type": "subagents"}, {"type": "compacts"}])]}, 120))
        self.assertIn("✓ 3/7 Running the tests", row)
        self.assertIn("▸ Edit render.py", row)
        self.assertIn("◇ 2 agents", row)
        self.assertIn("⟲ 1 compaction", row)


if __name__ == "__main__":
    unittest.main()
