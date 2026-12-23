<div align="center">

<img src="https://raw.githubusercontent.com/wezter96/bloodhook/main/docs/banner.svg" alt="bloodhook: Git hooks, written in Blood" width="720">

**[lefthook](https://github.com/evilmartians/lefthook), rewritten in [Blood](https://github.com/anomalyco/blood).**
Same config. Same commands. Less waiting.

[Try it](#try-it) · [Speed](#speed) · [Compatibility](#how-close-is-it-to-lefthook-233) · [Tests](#tests)

</div>

> [!WARNING]
> **Alpha, version 0.0.3.** Blood itself is early pre-alpha. bloodhook runs on macOS with Apple silicon and on x64 Linux. This is an independent project, not made or endorsed by the lefthook or Blood teams.

## Speed

<div align="center">
<img src="https://raw.githubusercontent.com/wezter96/bloodhook/main/docs/speed.svg" alt="Bar charts of bloodhook, lefthook, hk and prek. bloodhook is lowest in run time, commit time and CPU time." width="900">
</div>

| Median of 40 rounds | bloodhook | lefthook | hk | prek |
|---|---:|---:|---:|---:|
| Two tiny jobs | **3.9 ms** | 11.0 ms | 9.9 ms | 8.0 ms |
| Six jobs on changed files, 2,000 files | **7.7 ms** | 16.5 ms | 15.5 ms | 14.9 ms |
| Whole `git commit`, 2,000 files | **14.5 ms** | 25.7 ms | 23.8 ms | 26.4 ms |
| CPU time for that commit | **32 ms** | 51 ms | 56 ms | 46 ms |

The same commit with no hooks took about 6 ms.

**Read these with care.** The jobs do almost nothing, so this measures the hook tool and not your linters. If your linter takes five seconds, you still wait five seconds. hk also has per-file locks, so many fixers can safely run side by side and only take turns on files they share. That can save real time in projects with many fixers. These jobs don't show it, and bloodhook doesn't have it. The [raw numbers](docs/bench.txt) and the [script](tests/bench.py) are here.

## Try it

In a project with a `lefthook.yml`, on a Mac with Apple silicon or on x64 Linux:

```sh
npm install --save-dev bloodhook
npx bloodhook install
```

To build it yourself you need [Blood](https://github.com/anomalyco/blood#get-started) 0.0.19. On Linux you also need `clang`:

```sh
git clone https://github.com/wezter96/bloodhook && cd bloodhook
blood pkg fetch
blood build --release -o bloodhook
```

The commands, options and `LEFTHOOK_*` variables are lefthook's, so [its documentation](https://lefthook.dev) applies. To go back, run `lefthook install --force`.

## How close is it to lefthook 2.3.3?

- It passes all 67 of lefthook's own end-to-end tests: `tests/suite.sh ./bloodhook`.
- In 362 side-by-side commands, 331 gave the same output, about 19 of them with parallel jobs in another order. In 21, both failed with the same exit code but different words. The other 10 come from the date, shell, glob and colour differences below: `tests/compare.py`.
- Jobs on a real terminal, and hooks whose program is gone: `tests/terminal.py`.
- In 90 random repos with staged, unstaged and partly staged changes, both tools left the files and the index in the same state: `tests/fuzz.py`.

What differs:

- If a Git hook cannot find the program, for example after a cleared package cache, it stops the commit or push. lefthook lets it through. Set `assert_lefthook_installed: false` for lefthook's behaviour.
- `self-update` doesn't work. There is no version for Windows, Intel Macs or ARM Linux.
- Telemetry is sent with `curl`. Without `curl`, nothing is sent.
- `file_types` knows fewer old Office formats.
- Jobs start with `/bin/sh`, not the first `sh` on `PATH`.
- `?` in a glob also matches letters such as `ü`. Against the two Go glob libraries, 3 and 17 of 60,000 random patterns gave another answer. `NO_COLOR` removes all colour.
- A bare date in `env`, such as `D: 2020-01-02`, is text here. lefthook refuses the config.
- `interactive` jobs can read what you type. In our terminal test, lefthook's got an empty line.
- Files that a `stage_fixed` job didn't change aren't added again. After fetching `remotes`, unnamed local jobs aren't doubled.
- About 60 parallel jobs run at once. More than that wait for a free place.
- The hook files call bloodhook by its path before looking for `lefthook`.
- `version` prints `2.3.3`, the lefthook version it follows, so `min_version` keeps working. The run header and telemetry say `lefthook` too. `version --full` adds bloodhook's own.

## Why is it faster?

- One `git status` answers what lefthook asks with five Git commands.
- Simple commands start directly, without a shell in between.
- The program itself starts faster and uses less memory.
- The hook file starts one process fewer, unless you rename the program to `lefthook`.

YAML stays. Reading a real config takes about 0.1 ms, so another format would gain nothing.

Reading Git's index directly instead of starting `git` would gain little: `git status` takes about 3 ms of that commit, and a home-made answer can be wrong in many special cases. Compiler flags such as `--opt 3` and `--lto full` made no difference.

## Tests

```sh
blood test
tests/suite.sh ./bloodhook                               # needs Go and network
python3 tests/compare.py path/to/lefthook ./bloodhook
python3 tests/fuzz.py path/to/lefthook ./bloodhook
python3 tests/live.py path/to/lefthook ./bloodhook       # prints signals, terminal and parallel runs
python3 tests/bench.py 40 bloodhook=./bloodhook lefthook=path/to/lefthook hk=path/to/hk prek=path/to/prek
```

## Licence

MIT. bloodhook is a port and contains texts and logic from lefthook, doublestar and mimetype. See [LICENSE](LICENSE).
