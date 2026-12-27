"""Identify the resumed activity's Android task in the disposable picker check."""
import re


def task_of(dump,package):
    rows=re.findall(r'(?:topResumedActivity|mResumedActivity)\s*[:=]\s*ActivityRecord\{([^}\n]+)\}',dump)
    tasks={int(m[1]) for row in rows if (m:=re.search(r'\bu0 '+re.escape(package)+r'/\S+\s+t([1-9]\d*)\b',row))}
    if len(tasks)!=1:raise ValueError('No unique resumed task for '+package)
    return tasks.pop()
