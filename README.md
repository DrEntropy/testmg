# Glimmer 1.5 builds a Turing machine

**19 December 2026 · OpenCode Build agent · Apple M3 Ultra, 96 GiB unified memory**

Ollama finished in **2m 11s** and Muse Inference in **3m 17s**. Ollama took
65.756 seconds less (33.4%) on this task. Both engines incremented every
binary string up to ten bits correctly. The Ollama editor kept a
replacement rule after a deletion. The Muse editor silently dropped it.

This was one attempt per setup. The timings cover an entire coding task,
including tool use and tests. They cannot isolate inference speed. The
OpenCode versions, weight formats and number of tool calls differed.
The earlier OpenRouter pilot is excluded from the comparison.

## What each model saw

The two local runs started from [the same three files](skeleton/) at
`55ec6e8`. The README asks for a Flask app with a binary increment machine,
an editable transition table, a trace, and step and run controls. Both used
**low** reasoning effort and this prompt, with one trailing space on the
Muse Inference run.

> this is a skeleton of a project, just a readme . please complete it.

| Recorded by OpenCode | Muse Inference | Ollama |
|---|---:|---:|
| Result commit | `9bf21ce` | `90a2355` |
| Branch at the time | `main` | `glimmer-ollama` |
| OpenCode | 2.5.1 | 2.6.4 |
| Start → finish (Phoenix) | 14:31:49 → 14:35:05 | 15:25:17 → 15:27:28 |
| Elapsed | 196.768 s | 131.012 s |
| Assistant turns | 19 | 14 |
| Tool calls, including failed attempts | 23 | 19 |
| Input tokens | 15,059 | 11,681 |
| Output tokens | 7,350 | 7,434 |
| Reasoning tokens | 896 | 0 reported |
| Cache reads in tokens | 262,433 | 179,215 |

[Run records](runs.json) preserve the exact prompts, full commit IDs,
timestamps and token counters from the local OpenCode database. Timing
starts at the user message and ends at the final assistant completion.
It excludes the initial model pull, any loading before the prompt and
the later Git commit. Ollama had loaded the model before the prompt.
OpenCode recorded reasoning activity on both runs, so the zero in Ollama's
token counter cannot establish that the model skipped reasoning.

### Local runtimes

- **Muse Inference** used the Glimmer 1.5 30B ExecuTorch Metal INT4 text
  export. Its model configuration listed DFlash as enabled.
- **Ollama 0.40.25** selected MLX on the M3 Ultra GPU through Metal for
  `muse-glimmer-1.5:latest`. The downloaded model used NVFP4. The server
  logged a DFlash 2 draft model and accepted speculative tokens during
  the run. The ordinary tag selected this backend on this Mac.

The Muse model configuration recorded SHA-256
`43fa4068d0709a7c430ebed4ed8ee642a3778fc69f6767c6a038d0581ac37a6c`
for `model.pte`. The Ollama manifest had SHA-256
`7f96bfba070b8a4c5d36b18d07aaccce8e7ac6b9863979755f747ffa084c65ed`.
The hashes identify different kinds of artifacts. A future pull of
`latest` may return a different build.

## Did Ollama see the other implementation?

**No evidence of that in the recorded actions.** Both result commits
have the skeleton as their sole parent. Ollama's 19 calls comprised six
reads, seven writes, three edits and three shell calls. The reads covered
the three skeleton files and three directory listings. The listing for
`src/testmg` contained zero entries. Its only Git command was
`git status --short`, after it wrote the implementation.

Replaying the recorded writes and successful edits reproduced every
committed source and test file byte for byte for both local runs. This
checks the recorded actions. The repository still contained the other
branch, so the setup did not enforce isolation.

## What worked and what broke

| Check | Muse Inference | Ollama |
|---|---|---|
| Tests written by the model | 18 passed | 14 passed |
| Independent binary increment cases | 2,047 passed | 2,047 passed |
| Delete a middle transition, add its replacement, apply | Replacement lost | Replacement saved |
| Run response cookie for 300 ones | 5,837 bytes | 9,022 bytes |
| Resume after a step limit | Requires reset | Requires reset |
| Trace storage | One record per transition | Full tape string per step |
| Transition lookup | Dictionary | Linear scan |

The cookie test triggered Werkzeug's 4,093-byte warning on both local
builds. A browser can discard an oversized cookie and lose progress.
Ollama's trace can grow quadratically as the machine writes new cells.

The editor test removed the second default row and added a new rule
for `q0` reading `1`. Muse reused an existing field index and silently
dropped the new rule in a simulated form submission. Chrome serialized
all six rows for Ollama, and Flask applied the replacement. This check
was performed separately from the automated script.

Other findings from the review include Muse's `Machine.from_rows`
leaving the initial tape empty and Ollama returning HTTP 500 for a
nonnumeric `max_steps` in `/api/run`. Ollama offers a JSON API.
Muse provides a restore-default button. The self-written suites missed
the editor and cookie failures.

## Recheck the saved builds

Use Git and uv in a clone that contains both implementation commits.
The default checks cover only the two local builds.

```sh
git switch experiment-notes
uv run --script verify.py
git diff 9bf21ce 90a2355 -- src tests
```

[verify.py](verify.py) runs each suite in a separate temporary directory
with Flask 3.1.3 and pytest 9.2.0. It checks every binary string of
length 0 through 10 at the engine level, preserving leading zeros and
treating an empty tape as zero. It also measures the run response's
`Set-Cookie` header value after resetting to 300 ones. The cookie probe
reports warnings without failing the arithmetic tests. Exact sizes can vary
with dependency versions. The script needs neither an inference server
nor the original OpenCode database.

## Repeat the coding task

For each new attempt, export only the skeleton into a fresh directory
outside the original repository. This excludes branches, test answers
and this report from the starting directory.

```sh
trial=$(mktemp -d)
git archive 55ec6e8 | tar -x -C "$trial"
cd "$trial"
git init -q
```

Launch one provider per directory with `muse-inference serve opencode`
or `ollama launch opencode --model muse-glimmer-1.5`. Start a new Build
session, explicitly select **low**, and reuse the local prompt above.
For a stronger comparison, pin the same OpenCode build and settings,
match warm-up conditions, alternate run order and collect at least
three trials per setup. Record elapsed time, tool calls and independent
test results for every attempt, including failures. Report median times
and the range separately from the pass rate.

## Appendix · OpenRouter pilot

The first run took **3m 05s** with OpenCode 2.5.1 and **medium** effort.
Its prompt was different.

> Create teh project described in the readme.

The original README was a single sentence. The agent had to add Flask
and pytest. Its longer README became the basis for the later skeleton.
The starting files, task, and reasoning level all differed. No matching
OpenRouter trial was run, so its time and results cannot support a
provider ranking.

The original working files were deleted before the first commit.
[The recovered snapshot](archive/openrouter/) contains the README,
source and tests reconstructed from OpenCode file writes and successful
edits. The historical dependency environment was not recovered. All 18
tests and the 2,047 arithmetic cases passed when checking the recovered
files. The blank editor row submitted a default move and blocked ordinary
edits. The server stored one machine across all clients.

To check the archived files as well, use
`uv run --script verify.py --include-pilot`. This runs existing code locally
without sending a prompt to OpenRouter.
