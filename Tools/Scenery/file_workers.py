"""Bounded concurrent file operations; exceptions stop the stage, not acceptance checks."""
import concurrent.futures as cf,collections
def each(function,rows,workers=4):
 rows=iter(rows)
 with cf.ThreadPoolExecutor(max_workers=workers) as pool:
  pending=collections.deque()
  for _ in range(workers*8):
   row=next(rows,None)
   if row is not None:pending.append(pool.submit(function,row))
  while pending:
   yield pending.popleft().result()
   row=next(rows,None)
   if row is not None:pending.append(pool.submit(function,row))
