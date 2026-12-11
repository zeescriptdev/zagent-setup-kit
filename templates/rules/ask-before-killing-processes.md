# Ask before killing processes

Never kill a process you did not start.

- Only terminate processes whose pid you recorded when you started them.
- Never use broad name-based kill patterns (`pkill <name>`, `killall`): they can take down
  unrelated work, including the user's.
- If a process you did not start looks stuck or harmful, report it with its pid and command line
  and ask before touching it.