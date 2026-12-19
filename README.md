# Glimmer 1.5 with Muse Inference and Ollama

On December 19, 2026, we asked Glimmer 1.5 to build a Flask app that
shows how a Turing machine adds one to a binary number. We used OpenCode
on an M3 Ultra Mac with 96 GB of memory.

**Ollama took 2 minutes 11 seconds. Muse Inference took 3 minutes 17 seconds.**
Ollama took about 33% less time on this task.

We timed each run from the prompt to the final reply, including tool calls
and tests. Ollama had already loaded the model. We ran each setup once,
using different OpenCode versions and model formats. These results tell
us little about which provider would be faster on other tasks.

## Results

| Check | Muse Inference | Ollama |
|---|---:|---:|
| Tests the model wrote | 18 of 18 passed | 14 of 14 passed |
| Independent arithmetic tests | 2,047 of 2,047 passed | 2,047 of 2,047 passed |
| Delete a rule and add a replacement | Lost the new rule | Saved the new rule |
| Cookie size after running on 300 ones | 5,837 bytes | 9,022 bytes |

We tested every binary input up to 10 digits long, including leading
zeros and an empty tape.

Both apps saved the run history in a cookie. With 300 ones as input,
both exceeded Flask’s 4,093-byte warning threshold. A browser may discard
the cookie and lose the run. The Ollama app copied the entire tape at
each step, which made its cookie larger.

We tested the editors separately by deleting the second rule and adding
a replacement. In a simulated form submission, the Muse app reused a row
number and lost the new rule without warning. In the Ollama app, Chrome
submitted all six rules and Flask saved the replacement.

Both apps required a reset after reaching the step limit.

- In the Muse app, `Machine.from_rows()` ignored the starting input.
- In the Ollama app, sending text for `max_steps` to `/api/run` caused
  a server error (HTTP 500).

## Setup

Both runs used OpenCode’s Build agent, **low** reasoning and the same
[project files](skeleton/) from commit `55ec6e8`. The Muse prompt had
one extra space at the end.

> this is a skeleton of a project, just a readme . please complete it.

| Run details | Muse Inference | Ollama |
|---|---|---|
| Branch | [`muse-glimmer`](https://github.com/DrEntropy/testmg/tree/muse-glimmer) | [`glimmer-ollama`](https://github.com/DrEntropy/testmg/tree/glimmer-ollama) |
| Commit | `9bf21ce` | `90a2355` |
| OpenCode version | 2.5.1 | 2.6.4 |
| GPU software | ExecuTorch with Metal | MLX with Metal |
| Model format | INT4 | NVFP4 |
| Assistant turns | 19 | 14 |
| Tool calls | 23 | 19 |
| Input tokens | 15,059 | 11,681 |
| Output tokens | 7,350 | 7,434 |

[The OpenCode records](runs.json) include exact times, prompts and token
counts. OpenCode recorded reasoning in both runs, even though it reported
zero reasoning tokens for Ollama.

<details>
<summary>Model files and settings</summary>

Muse Inference used the Glimmer 1.5 30B text model. Its settings showed
DFlash enabled. Ollama 0.40.25 used `muse-glimmer-1.5:latest`. Its logs
confirmed that DFlash 2 ran on this task.

The `latest` tag can change. These SHA-256 hashes identify the files used.

- Muse `model.pte` — `43fa4068d0709a7c430ebed4ed8ee642a3778fc69f6767c6a038d0581ac37a6c`
- Ollama manifest — `7f96bfba070b8a4c5d36b18d07aaccce8e7ac6b9863979755f747ffa084c65ed`

</details>

## Access to the other branch

The Ollama run had access to the Muse branch. None of the 19 recorded
tool calls read it. The agent ran its only Git command,
`git status --short`, after writing the app.

For both runs, replaying OpenCode’s recorded edits reproduced every
committed source and test file exactly.

## Run the tests

Use a clone that contains both commits. You’ll need Git and uv.

```sh
git switch main
uv run --script verify.py
```

[The script](verify.py) runs both test suites, checks the arithmetic and
reports cookie sizes. It needs no model or OpenCode history.

To compare the code, run `git diff 9bf21ce 90a2355 -- src tests`.

## Repeat the experiment

Run these commands from the repository for each attempt. They copy only
the starting files into a new directory.

```sh
trial=$(mktemp -d)
git archive 55ec6e8 | tar -x -C "$trial"
cd "$trial"
git init -q
```

Run one of these commands in that directory.

- Muse Inference — `muse-inference serve opencode`
- Ollama — `ollama launch opencode --model muse-glimmer-1.5`

Start a new Build session, select **low** reasoning and paste the prompt
from [Setup](#setup).

Use the same OpenCode version and settings for both providers. Load each
model before starting the timer. Alternate providers and run each at
least three times. Compare median times, ranges and failures.

## OpenRouter pilot

We excluded the earlier OpenRouter run from the comparison. It used
medium reasoning, a one-sentence README and a different prompt.

> Create teh project described in the readme.

The agent also had to add Flask and pytest. It wrote the longer README
that we used for the two local runs.

We [recovered the pilot files](archive/openrouter/) from OpenCode’s
history after the originals were deleted. We couldn’t recover the exact
dependency versions. To test the recovered code locally, run
`uv run --script verify.py --include-pilot`. This does not contact OpenRouter.
