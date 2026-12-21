# Lab 1 Stretch Challenge: solution

Goal: a short Git command that shows your history with its checkpoints.

```bash
git config alias.lg "log --oneline --decorate"
git lg
```

Output (your commit id will differ):

```text
3f2a9c1 (HEAD -> main, tag: lab-01) Lab 1: data room repo, README, deal brief
```

Why it works: `git config alias.<name> "<command>"` saves a nickname for a Git command in this
repository's settings (`.git/config`), so `git lg` runs `git log --oneline --decorate`.
`--oneline` prints one line per commit and `--decorate` adds the branch and tag names.

To make the nickname work in every repository on your computer, add `--global`:

```bash
git config --global alias.lg "log --oneline --decorate"
```
