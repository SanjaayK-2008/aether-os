"""Terminal shell and safe, JSON-backed virtual filesystem for AETHER OS."""
import json
import shlex
import time
from datetime import datetime
from pathlib import PurePosixPath


class AetherShell:
    def __init__(self):
        self.fs = {"/": {"type": "dir", "children": {}, "mtime": time.time()}}
        self.cwd = "/home/user"
        self.user = "user"
        self.last_status = 0
        self.running = True
        self.started = time.time()
        self.history = []
        self.store = "data/filesystem.json"
        self._load()
        self._seed()

    def _load(self):
        try:
            with open(self.store, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "/" in data:
                self.fs = data
        except (OSError, ValueError):
            pass

    def _save(self):
        import os
        os.makedirs("data", exist_ok=True)
        temp = self.store + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(self.fs, f, ensure_ascii=False, indent=2)
        os.replace(temp, self.store)

    def _seed(self):
        for p in ("/bin", "/boot", "/dev", "/etc", "/home", "/home/user", "/tmp", "/var", "/var/log"):
            self.mkdir(p, parents=True, quiet=True)
        for p, content in (("/etc/hostname", "aether\n"), ("/etc/os-release", "NAME=AETHER OS\nVERSION=1.0\n"), ("/etc/motd", "Welcome to AETHER OS.\n")):
            if self.node(p) is None:
                self.write(p, content)
        self._save()

    def resolve(self, path):
        if not path:
            path = self.cwd
        raw = path if path.startswith("/") else self.cwd.rstrip("/") + "/" + path
        parts = []
        for part in raw.split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if parts:
                    parts.pop()
            else:
                parts.append(part)
        return "/" + "/".join(parts)

    def node(self, path):
        path = self.resolve(path)
        if path == "/":
            return self.fs["/"]
        node = self.fs["/"]
        for part in path.strip("/").split("/"):
            if node.get("type") != "dir" or part not in node["children"]:
                return None
            node = node["children"][part]
        return node

    def parent(self, path):
        full = self.resolve(path)
        if full == "/":
            raise ValueError("cannot modify the root directory")
        parent_path, name = str(PurePosixPath(full).parent), PurePosixPath(full).name
        parent = self.node(parent_path)
        if parent is None or parent.get("type") != "dir":
            raise ValueError("parent directory does not exist")
        return parent, name, full

    def mkdir(self, path, parents=False, quiet=False):
        full = self.resolve(path)
        if full == "/":
            return
        if parents:
            cur = ""
            for part in full.strip("/").split("/"):
                cur += "/" + part
                if self.node(cur) is None:
                    p, n, _ = self.parent(cur)
                    p["children"][n] = {"type": "dir", "children": {}, "mtime": time.time()}
            return
        p, n, _ = self.parent(full)
        if n in p["children"]:
            raise ValueError("path already exists")
        p["children"][n] = {"type": "dir", "children": {}, "mtime": time.time()}

    def write(self, path, content, append=False):
        p, n, _ = self.parent(path)
        old = p["children"].get(n)
        if old and old.get("type") != "file":
            raise ValueError("not a regular file")
        data = (old.get("content", "") if old and append else "") + content
        p["children"][n] = {"type": "file", "content": data, "mtime": time.time()}

    def boot(self):
        print("AETHER OS — Synthetic Kernel Environment\n")
        for label in ("Kernel initialization", "Memory manager", "Virtual filesystem", "Process scheduler", "Shell initialization"):
            print(f"[ OK ] {label}")
        print("\nAETHER OS v1.0 — compact edition")
        print("Type 'help' to view available commands.\n")

    def prompt(self):
        shown = "~" + self.cwd[len("/home/user"):] if self.cwd == "/home/user" or self.cwd.startswith("/home/user/") else self.cwd
        return f"{self.user}@aether:{shown}{'#' if self.user == 'root' else '$'} "

    def run(self):
        while self.running:
            try:
                line = input(self.prompt())
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if line.strip():
                self.execute_line(line)

    def execute_line(self, line, capture=False):
        # Small shell subset: pipelines, semicolon sequencing, and > / >> redirection.
        if line.strip():
            self.history.append(line)
        output = ""
        for segment in line.split(";"):
            if not segment.strip():
                continue
            try:
                redir = None
                append = False
                for op in (">>", ">"):
                    if op in segment:
                        segment, redir = segment.split(op, 1)
                        append = op == ">>"
                        redir = shlex.split(redir.strip())[0]
                        break
                pipe_text = ""
                for part in segment.split("|"):
                    args = shlex.split(part.strip())
                    if args:
                        pipe_text = self.command(args, pipe_text)
                if redir:
                    self.write(redir, pipe_text + ("\n" if pipe_text and not pipe_text.endswith("\n") else ""), append)
                    self._save()
                else:
                    output += pipe_text
            except (ValueError, IndexError) as e:
                output += f"aether: {e}\n"
                self.last_status = 1
        if not capture and output:
            print(output, end="" if output.endswith("\n") else "\n")
        return output

    def command(self, a, stdin=""):
        cmd, args = a[0], a[1:]
        try:
            if cmd == "help":
                return (
                    "Commands: help, history, pwd, ls, cd, find, mkdir, rmdir, touch, "
                    "cat, head, tail, echo, rm, cp, mv, tree, edit, grep, wc, clear, "
                    "date, uptime, whoami, uname, sysinfo, reboot, exit\n"
                    "Try: mkdir notes; cd notes; echo hello > note.txt; cat note.txt\n"
                )
            if cmd == "pwd": return self.cwd + "\n"
            if cmd == "whoami": return self.user + "\n"
            if cmd == "uname": return "AETHER aether 1.0 Synthetic\n"
            if cmd == "date": return datetime.now().astimezone().strftime("%a %b %d %H:%M:%S %Z %Y\n")
            if cmd == "uptime": return f"up {int(time.time()-self.started)} seconds\n"
            if cmd == "sysinfo": return "AETHER OS 1.0 | 4 virtual CPUs | 512 MB simulated RAM | filesystem: JSON\n"
            if cmd == "clear":
                if not stdin: print("\033[2J\033[H", end="")
                return ""
            if cmd == "echo": return " ".join(args) + "\n"
            if cmd == "cd":
                target = self.resolve(args[0] if args else "/home/user")
                n = self.node(target)
                if not n or n["type"] != "dir": raise ValueError(f"cd: no such directory: {target}")
                self.cwd = target
                return ""
            if cmd == "ls":
                target = args[-1] if args and not args[-1].startswith("-") else "."
                n = self.node(target)
                if not n: raise ValueError(f"ls: no such path: {target}")
                if n["type"] == "file": return PurePosixPath(self.resolve(target)).name + "\n"
                names = sorted(n["children"])
                if "-a" in args or "-la" in args: names = [".", ".."] + names
                if "-l" in args or "-la" in args: return "\n".join(("d" if n["children"][x]["type"] == "dir" else "-") + "rw-r--r--  " + x for x in names) + ("\n" if names else "")
                return "  ".join(names) + ("\n" if names else "")
            if cmd == "mkdir":
                if not args: raise ValueError("usage: mkdir [-p] PATH")
                par = "-p" in args; paths = [x for x in args if not x.startswith("-")]
                for p in paths: self.mkdir(p, parents=par)
                self._save(); return ""
            if cmd == "touch":
                for p in args:
                    if self.node(p) is None: self.write(p, "")
                self._save(); return ""
            if cmd == "cat":
                if not args: return stdin
                out = ""
                for p in args:
                    n = self.node(p)
                    if not n or n["type"] != "file": raise ValueError(f"cat: no such file: {p}")
                    out += n["content"]
                return out
            if cmd in ("head", "tail"):
                count = 10
                paths = args[:]
                if paths and paths[0] == "-n":
                    if len(paths) < 2:
                        raise ValueError(f"usage: {cmd} [-n COUNT] [FILE]")
                    try:
                        count = max(0, int(paths[1]))
                    except ValueError:
                        raise ValueError(f"{cmd}: line count must be a number")
                    paths = paths[2:]
                if len(paths) > 1:
                    raise ValueError(f"usage: {cmd} [-n COUNT] [FILE]")
                if paths:
                    node = self.node(paths[0])
                    if not node or node["type"] != "file":
                        raise ValueError(f"{cmd}: no such file: {paths[0]}")
                    text = node["content"]
                else:
                    text = stdin
                lines = text.splitlines()
                selected = lines[:count] if cmd == "head" else lines[-count:] if count else []
                return "\n".join(selected) + ("\n" if selected else "")
            if cmd == "history":
                return "".join(f"{i}  {line}\n" for i, line in enumerate(self.history, 1))
            if cmd == "find":
                if len(args) > 1:
                    raise ValueError("usage: find [PATH]")
                root = self.resolve(args[0] if args else ".")
                node = self.node(root)
                if not node:
                    raise ValueError(f"find: no such path: {root}")
                paths = [root]

                def walk(directory, path):
                    if directory["type"] != "dir":
                        return
                    for name in sorted(directory["children"]):
                        child_path = path.rstrip("/") + "/" + name
                        paths.append(child_path)
                        walk(directory["children"][name], child_path)

                walk(node, root)
                return "\n".join(paths) + "\n"
            if cmd == "rmdir":
                if not args:
                    raise ValueError("usage: rmdir DIRECTORY")
                for path in args:
                    full = self.resolve(path)
                    if self.cwd == full or self.cwd.startswith(full.rstrip("/") + "/"):
                        raise ValueError("cannot remove the current directory or one of its parents")
                    parent, name, _ = self.parent(full)
                    item = parent["children"].get(name)
                    if not item:
                        raise ValueError(f"rmdir: no such directory: {path}")
                    if item["type"] != "dir":
                        raise ValueError(f"rmdir: not a directory: {path}")
                    if item["children"]:
                        raise ValueError(f"rmdir: directory not empty: {path}")
                    del parent["children"][name]
                self._save()
                return ""
            if cmd == "rm":
                for pth in args:
                    if pth.startswith("-"): continue
                    p,n,full=self.parent(pth); item=p["children"].get(n)
                    if not item: raise ValueError(f"rm: no such path: {pth}")
                    if item["type"] == "dir" and item["children"] and "-r" not in args: raise ValueError("directory not empty (use rm -r)")
                    del p["children"][n]
                self._save(); return ""
            if cmd in ("cp", "mv"):
                paths=[x for x in args if not x.startswith("-")]
                if len(paths)!=2: raise ValueError(f"usage: {cmd} SOURCE DEST")
                src,dst=paths; item=self.node(src)
                if not item: raise ValueError(f"{cmd}: no such path: {src}")
                if item["type"]=="dir": raise ValueError("directory copy/move is not in the compact build")
                p,n,full=self.parent(dst); p["children"][n]=json.loads(json.dumps(item))
                if cmd=="mv": del self.parent(src)[0]["children"][self.parent(src)[1]]
                self._save(); return ""
            if cmd == "tree":
                root=args[0] if args else "."; n=self.node(root)
                if not n: raise ValueError("tree: path not found")
                lines=[self.resolve(root)]
                def walk(node,prefix=""):
                    if node["type"]!="dir": return
                    names=sorted(node["children"])
                    for i,name in enumerate(names):
                        last=i==len(names)-1; lines.append(prefix+("└── " if last else "├── ")+name)
                        if node["children"][name]["type"]=="dir": walk(node["children"][name],prefix+("    " if last else "│   "))
                walk(n); return "\n".join(lines)+"\n"
            if cmd == "edit":
                if len(args)!=1: raise ValueError("usage: edit FILE")
                old=self.node(args[0]); lines=old.get("content","").splitlines() if old else []
                print("AETHER Line Editor — type text, then a line containing .save to write or .quit to cancel")
                if lines: print("\n".join(f"{i+1} | {s}" for i,s in enumerate(lines)))
                while True:
                    line=input("edit> ")
                    if line==".save": self.write(args[0],"\n".join(lines)+("\n" if lines else "")); self._save(); return "Saved.\n"
                    if line==".quit": return "Cancelled.\n"
                    lines.append(line)
            if cmd == "exit":
                self.running = False
                return ""
            if cmd == "reboot":
                self.cwd="/home/user"; return "AETHER restarted.\n"
            if cmd == "grep":
                if not args: raise ValueError("usage: grep PATTERN [FILE]")
                text=self.command(["cat",args[1]]) if len(args)>1 else stdin
                return "".join(line+"\n" for line in text.splitlines() if args[0] in line)
            if cmd == "wc":
                text=self.command(["cat",args[0]]) if args else stdin
                return f"{len(text.splitlines())} {len(text.split())} {len(text)}\n"
            raise ValueError(f"command not found: {cmd}")
        except EOFError:
            raise
        except (ValueError, IndexError, KeyError) as e:
            return f"aether: {e}\n"
