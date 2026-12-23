# bloodhook

[lefthook](https://github.com/evilmartians/lefthook), rewritten in [Blood](https://github.com/anomalyco/blood). It reads the same config files and runs the same hooks with less overhead.

> [!WARNING]
> **Alpha, version 0.0.1.** Blood itself is early pre-alpha. So far bloodhook has only been built and tested on macOS with Apple silicon. This is an independent project, not made or endorsed by the lefthook or Blood teams.

![Bar charts of bloodhook, lefthook, hk and prek. bloodhook is lowest in run time, commit time, CPU time and memory.](docs/speed.svg)

| Median of 30 rounds | bloodhook | lefthook | hk | prek |
|---|---:|---:|---:|---:|
| Two tiny jobs | **118 ms** | 297 ms | 274 ms | 151 ms |
| Six jobs on changed files, 2,000 files | **125 ms** | 345 ms | 342 ms | 208 ms |
| Whole `git commit`, 2,000 files | **242 ms** | 484 ms | 364 ms | 384 ms |
| CPU time for that commit | **110 ms** | 242 ms | 188 ms | 154 ms |
| Peak memory in that commit | **8 MB** | 17 MB | 16 MB | 15 MB |

The same commit with no hooks took about 103 ms.

**Read these with care.** The jobs do almost nothing, so this measures the hook tool and not your linters. If your linter takes five seconds, you still wait five seconds. The computer was busy, so trust the ratios more than the milliseconds. hk can also run fixers that touch the same files at the same time, which saves real time in projects with many fixers. These jobs don't show that, and bloodhook can't do it. The [raw numbers](docs/bench.txt) and the [script](tests/bench.py) are here.

## Try it

You need [Blood](https://github.com/anomalyco/blood#get-started) 0.0.19.

```sh
git clone https://github.com/wezter96/bloodhook && cd bloodhook
blood build -o bloodhook
```

Then, in a project with a `lefthook.yml`:

```sh
/path/to/bloodhook install
```

The commands, options and `LEFTHOOK_*` variables are lefthook's, so [its documentation](https://lefthook.dev) applies. To go back, run `lefthook install --force`.

## How close is it to lefthook 2.3.3?

- It passes all 67 of lefthook's own end-to-end tests: `tests/suite.sh ./bloodhook`.
- In 357 side-by-side commands, 317 gave identical output and 14 more only differed in the order of parallel jobs. In 21, both refused the config with the same exit code but different words. The other 5 come from the shell, glob and colour differences below: `tests/compare.py`.
- In 90 random repos with staged and unstaged changes, both tools left the files and the index in the same state: `tests/fuzz.py`.

What differs:

- `self-update` doesn't work. There is no Windows version.
- Telemetry is sent with `curl`. Without `curl`, nothing is sent.
- `file_types` knows fewer old Office formats.
- Jobs start with `/bin/sh`, not the first `sh` on `PATH`.
- `?` in a glob also matches letters such as `ü`, and `NO_COLOR` removes all colour.
- `version` prints `2.3.3`, the lefthook version it follows, so `min_version` keeps working. `version --full` adds bloodhook's own.

## Why is it faster?

- One `git status` answers what lefthook asks with five Git commands.
- Simple commands start directly, without a shell in between.
- The program itself starts faster and uses less memory.
- The hook file starts one process fewer.

YAML stays. Reading a real config takes about 0.1 ms, so another format would gain nothing.

Next idea, borrowed from hk: read Git's index directly instead of starting `git`.

## Tests

```sh
blood test
tests/suite.sh ./bloodhook                               # needs Go and network
python3 tests/compare.py path/to/lefthook ./bloodhook
python3 tests/fuzz.py path/to/lefthook ./bloodhook
python3 tests/live.py path/to/lefthook ./bloodhook       # prints signals, terminal and parallel runs
python3 tests/bench.py 30 bloodhook=./bloodhook lefthook=path/to/lefthook hk=path/to/hk prek=path/to/prek
```

## Licence

MIT. bloodhook is a port and contains texts and logic from lefthook, doublestar and mimetype. See [LICENSE](LICENSE).
