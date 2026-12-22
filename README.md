# AETHER OS — compact edition

A small terminal-only operating system simulator written in Python. It has a custom command loop and a JSON-backed virtual filesystem. Commands only read and write files inside AETHER's virtual filesystem; they do not run host shell commands.

## Run

```powershell
python main.py
```

Try `help`, `mkdir notes`, `cd notes`, `echo hello > hello.txt`, `head -n 1 hello.txt`, `find /home/user`, `history`, and `edit hello.txt`. Use `rmdir` to remove an empty directory. Type `exit` or press Ctrl+C to leave. Data persists in `data/filesystem.json` beside the program.

This is intentionally a small starter simulator. It includes basic navigation, file operations, command history, text search and viewing, piping, output redirection, a line editor, and a few system information commands. Advanced kernel, networking, process, and package features from the large master prompt are not included.
