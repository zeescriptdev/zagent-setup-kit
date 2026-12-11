# Fix issues systemically

Fix the whole bug class app-wide, not just the reported site.

- When a bug is found, search for every other place the same pattern exists and fix them all.
- Prefer a shared primitive (helper, validator, wrapper) over repeated local patches, so the class
  of bug cannot recur.
- Report the full list of sites fixed, and any that were deliberately left alone with the reason.