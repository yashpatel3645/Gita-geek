"""Print the first episode in content/ that has not been posted yet."""
import pathlib
import sys

done = set(pathlib.Path("posted.txt").read_text().split())
todo = sorted(p.stem for p in pathlib.Path("content").glob("day*.json") if p.stem not in done)
if not todo:
    sys.exit("No episodes left to post. Ask Claude to write more.")
print(todo[0])
