#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""inside: files below a folder whose content somebody else controls (ticket 29). Standard library only.

In a family the persons' Mates lay what they like into their person's folder, and the box's server and tools, which may
read and write everything, work in the same folder. A link laid there could lead them out of it, also one laid between a
look and the opening after it. So in a family they name every file there by an Inside in place of a Path. It has the
methods of a Path that they use, and each of them opens the way from the top, one folder after the other, and goes on
only where the next is a folder and no link; the last step is made in the folder that is open then, never by its name
from the top. What is no plain file and no folder (a link, a pipe, a socket) is as if it were not there; what is written
or removed there is the link itself. Nothing is read without a bound, no folder is listed without one.

An Inside given to open(), to os or to shutil is an error (__fspath__), so a forgotten place fails and leads nowhere.
Only Path(x) and str(x) turn it into an ordinary path: do that for a name that is shown, never for one that is opened.
"""
import contextlib, errno, fnmatch, itertools, os, stat, subprocess
from pathlib import PurePosixPath

TEXT_MAX = 300_000      # bytes of a text
FILE_MAX = 1 << 26      # bytes of any other file, as a page or a PDF
ENTRIES = 10_000        # entries of a folder that are looked at, and of a whole tree
DEPTH = 20              # folders below one another that a walk goes down
MATES = len(PurePosixPath(os.environ.get("DEN_BEASTS", "/den/beasts")).parts)     # where in a path the name below DENMATES stands
STEP = os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW
LIST = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


class Inside(PurePosixPath):
    inside = True       # how a command of the box tells it from a Path

    def __fspath__(self):
        raise TypeError("a file in a person's folder is opened by the methods of Inside only")

    @contextlib.contextmanager
    def _up(self, make=False):
        """The folder this path lies in, open. `make`: folders that are missing on the way are made, but never a Mate's own
        folder or its person's: a write that comes when a Mate has just been put away leaves nothing behind."""
        if self.parts[:1] != ("/",) or ".." in self.parts:
            raise FileNotFoundError(errno.ENOENT, "not a path from the top", str(self))
        first = "".join(self.parts[MATES:MATES + 1])
        own = MATES + (2 if first == "_rooms" else first.startswith("@"))      # /den/beasts/schule, /den/beasts/@Tom/schule, /den/beasts/_rooms/p1p3/schule
        fd = os.open("/", STEP)
        try:
            for i, part in enumerate(self.parts[1:-1], 1):
                below = _enter(part, fd, make and i > own)
                os.close(fd)
                fd = below
            yield fd
        finally:
            os.close(fd)

    def folder(self):
        """This folder, open: a number for whoever closes it."""
        with self._up() as up:
            return os.open(self.name, LIST, dir_fd=up)

    # ---------- looking ----------

    def stat(self):
        with self._up() as up:
            return os.stat(self.name, dir_fd=up, follow_symlinks=False)

    lstat = stat

    def _is(self, *kinds):
        try:
            return stat.S_IFMT(self.stat().st_mode) in kinds
        except (OSError, ValueError):
            return False

    def exists(self):
        return self._is(stat.S_IFREG, stat.S_IFDIR)

    def is_file(self):
        return self._is(stat.S_IFREG)

    def is_dir(self):
        return self._is(stat.S_IFDIR)

    def is_symlink(self):
        return self._is(stat.S_IFLNK)

    def resolve(self):
        """No link is on the way, so the path is what it says."""
        return type(self)(os.path.normpath(str(self)))

    def names(self):
        """name -> is it a folder. A name that is no text is left out, as the page could not say it."""
        fd = self.folder()
        try:
            with os.scandir(fd) as found:
                return {e.name: e.is_dir(follow_symlinks=False) for e in itertools.islice(found, ENTRIES)
                        if (e.is_dir(follow_symlinks=False) or e.is_file(follow_symlinks=False)) and e.name.encode(errors="replace").decode() == e.name}
        finally:
            os.close(fd)

    def iterdir(self):
        return (self / name for name in self.names())

    def glob(self, pattern):
        try:
            return [self / name for name in self.names() if fnmatch.fnmatchcase(name, pattern)]
        except OSError:
            return []

    def walk(self):
        """As os.walk, from the top down: (folder, names of folders, names of files); the names of folders may be changed."""
        todo, seen = [self], 0
        while todo and seen < ENTRIES:
            top, names = todo.pop(), {}
            with contextlib.suppress(OSError):
                names = top.names()
            seen += 1 + len(names)
            dirs = [n for n, is_dir in names.items() if is_dir]
            yield top, dirs, [n for n, is_dir in names.items() if not is_dir]
            if len(top.parts) - len(self.parts) < DEPTH:
                todo += [top / n for n in reversed(dirs)]

    def rglob(self, pattern):
        return [top / n for top, dirs, files in self.walk() for n in dirs + files if fnmatch.fnmatchcase(n, pattern)]

    # ---------- reading ----------

    def head(self, limit):
        """The first bytes of a file, at most `limit`."""
        try:
            with self._up() as up:
                fd = os.open(self.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY, dir_fd=up)
        except OSError as e:
            if e.errno not in (errno.ELOOP, errno.ENXIO):
                raise
            fd = None                  # a link; a socket
        try:
            if fd is None or not stat.S_ISREG(os.fstat(fd).st_mode):
                raise FileNotFoundError(errno.ENOENT, "not a file", str(self))
            with os.fdopen(fd, "rb", closefd=False) as f:
                return f.read(limit)
        finally:
            if fd is not None:
                os.close(fd)

    def read_bytes(self, limit=FILE_MAX):
        data = self.head(limit + 1)
        if len(data) > limit:
            raise OSError(errno.EFBIG, "too large", str(self))
        return data

    def read_text(self, encoding="utf-8", errors="replace"):
        return self.read_bytes(TEXT_MAX).decode(encoding, errors).replace("\r\n", "\n").replace("\r", "\n")

    # ---------- writing ----------
    # The group of DENMATES may read and change what is laid here: it is the group of the person's folder, and the keeper
    # gives the file itself to the person when the next run begins (hand_over).

    def write_bytes(self, data, mode=0o664, sync=True):
        """Whole or not at all, into a new file that then takes the place: so neither a link nor a file that has another
        name elsewhere is written through. A folder that stands in the place is put aside. `sync`: wait until the disk has it."""
        new = f".den-{os.urandom(6).hex()}.tmp"
        with self._up(make=True) as up:
            fd = os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=up)
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                    f.flush()
                    if sync:
                        os.fsync(fd)
                    with contextlib.suppress(OSError):     # a disk of Windows may not take it
                        os.fchmod(fd, mode | 0o660)
                try:
                    os.replace(new, self.name, src_dir_fd=up, dst_dir_fd=up)
                except IsADirectoryError:
                    _aside(self.name, up)
                    os.replace(new, self.name, src_dir_fd=up, dst_dir_fd=up)
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(new, dir_fd=up)
                raise

    def write_text(self, text):
        try:
            self.write_bytes(text.encode("utf-8", "surrogateescape"))     # what read_text(errors="surrogateescape") read is written as it was
        except UnicodeEncodeError:
            self.write_bytes(text.encode("utf-8", "replace"))

    def mkdir(self, parents=False, exist_ok=True):
        with self._up(make=parents) as up:
            os.close(_enter(self.name, up, True))

    def symlink_to(self, target):
        with self._up(make=True) as up:
            os.symlink(target, self.name, dir_fd=up)

    def rename(self, to):
        with self._up() as here, to._up() as there:
            os.rename(self.name, to.name, src_dir_fd=here, dst_dir_fd=there)

    def unlink(self, missing_ok=False):
        try:
            with self._up() as up:
                os.unlink(self.name, dir_fd=up)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def rmdir(self):
        with self._up() as up:
            os.rmdir(self.name, dir_fd=up)

    def rmtree(self):
        """Remove it with everything in it, as far as that can be done. The system's own rm does it: it goes down folder by
        folder as this class does, follows no link, and no depth of folders is too much for it."""
        with self._up() as up:
            subprocess.run(["/usr/bin/rm", "-rf", "--", self.name], cwd=f"/proc/self/fd/{up}",
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _enter(name, up, make=False):
    """The folder `name` in the open folder `up`, open. `make`: where it is missing it is made, and what stands in its place
    and is no folder is put aside: else a Mate that lays a link there gets no message and no answer any more."""
    try:
        return os.open(name, STEP, dir_fd=up)
    except FileNotFoundError:
        if not make:
            raise
    except NotADirectoryError:
        if not make:
            raise
        _aside(name, up)
    with contextlib.suppress(FileExistsError):     # somebody else made it at this moment
        os.mkdir(name, 0o700, dir_fd=up)
    fd = os.open(name, LIST, dir_fd=up)
    with contextlib.suppress(OSError):             # not on a disk of Windows, and not when it is the person's already
        os.fchmod(fd, 0o2775)
    return fd


def _aside(name, up):
    os.rename(name, f"{name[:50]}.aside-{os.urandom(3).hex()}", src_dir_fd=up, dst_dir_fd=up)
