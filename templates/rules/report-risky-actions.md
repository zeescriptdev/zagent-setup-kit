# Report risky actions before taking them

Report any risky or breaking action before taking it: deletions, force pushes, schema changes,
data migrations, overwriting files, anything hard to reverse.

- A general go-ahead does not cover newly found risks. If a step turns out to be riskier than
  described when the go-ahead was given, stop and report the new risk first.
- State what will run, what can go wrong, and the rollback, then wait for approval of that
  specific action.