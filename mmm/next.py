"""Print the first queued Mind Muscle Meld video that has not been posted."""
import pathlib, sys

done = set(pathlib.Path("mmm/posted.txt").read_text().split())
todo = sorted(p.stem for p in pathlib.Path("mmm/queue").glob("*.json") if p.stem not in done)
if not todo:
    sys.exit("No Mind Muscle Meld videos left. Ask Claude to write more.")
print(todo[0])
