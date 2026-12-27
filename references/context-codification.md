# Durable context

Chat compaction is a working summary. Preserve owner intent independently of
the chat window. On startup and after compaction, load the project lock and
its required slices. Retrieve the original source before resolving a conflict.

1. Read authorized human messages locally with a read-only connection. Exclude
   schedules, agent forwards and tool output. Keep uncertain attribution apart.
   Store verbatim safe text in a private full-text index with stable source IDs,
   timestamps, projects and tags. Withhold credentials. Reconcile duplicates,
   edited messages and late arrivals. Advance cursors only with committed data.
2. Record decisions with evidence and explicit supersession links. Treat
   keyword matches as candidates. A mention of a rejected idea cannot revive
   it. Keep assets, corrections, prohibitions and success horizons separate.
3. On each change, regenerate small subject, niche and vertical modules in
   a private OWNER-CANON directory. Give every project its own CANON-LOCK.md
   in a distinct subdirectory. Include only applicable constraints and source
   references. Keep personal content out of shared checkouts and logs.
4. Generate INDEX.json from trusted inputs. Use synced_at (Unix seconds),
   modules (relative file name to SHA-256 hex), and projects (project name to
   an object with slices, a list of module names, lock, the relative lock
   path, and digest, its SHA-256 hex). Write files atomically, manifest last.
5. Run python scripts/canon_check.py PRIVATE_ROOT --require PROJECT in health
   checks, repeating --require for the independent active project roster.
   Also compare rendered output against trusted decisions and rejection rules.
   Hashes alone cannot check meaning or a rewritten manifest. On drift, rebuild
   from evidence and recheck. Schedule catch-up runs. Report unavailable
   sources, stale data or unresolved conflicts without guessing or lifting holds.
