# code_blind8 — authoring brief (for the task-writing agents)

Goal: a fresh, blind holdout of Python coding tasks for a local coding agent (Qwen 35B-A3B in a CLI harness). The holdout
compares two harness configurations, so tasks must be fair, deterministic and of realistic difficulty
(a strong model working alone should pass roughly 55-80%, lower on hard ones).

## Format (one JSON object per line, UTF-8, in `parts/<part>.jsonl`)

Keys: `id`, `title`, `done_criteria`, `module`, `hidden_test`, `hard` (bool), and for bug-fix/feature tasks `seed`
(JSON object: filename -> file content, the starting repo the agent sees). Exactly the same format as `../code_blind3/tasks.jsonl`
(read 2-3 lines of it and `../code_blind3/README.md` for style; do NOT copy its tasks or topics).

- `title`: the user request in Vietnamese, as a user would type it (1-3 sentences). For bug-fix tasks describe the wrong
  behaviour as a user would see it, never name the exact faulty line.
- `done_criteria`: Vietnamese, the complete spec: function signatures, return types, every rule the hidden tests check,
  including the edge cases. Hidden tests may ONLY check behaviour stated here (or the existing behaviour of the seed for
  bug-fix/feature tasks).
- `module`: the main module file name.
- `hidden_test`: pytest file content, 6-15 test functions, imports only the modules named in the spec, pure stdlib,
  deterministic, no network, no sleep, no file I/O outside tmp_path, whole file < 5 s.
- Reference solution in `reference/<id>/` (module files + `test_hidden.py` byte-identical to `hidden_test`; feature tasks also
  `test_existing.py`, which must also be part of the seed).

## Rules

- Bug-fix: seed = reference with 1-3 realistic faults injected; the UNMODIFIED seed must fail >= 3 hidden tests.
- Feature: seed (+ `test_existing.py`) has the old behaviour; the new parameter/behaviour must be threaded through several
  functions; the seed passes its own `test_existing.py`, and so does the reference.
- From-scratch: no seed.
- About 40% of your tasks carry a spec TRAP: an edge case stated explicitly in `done_criteria` that is easy to overlook or get
  "intuitively" wrong, and that the hidden tests check. Mark it in your notes (not in the task text).
- 25-30% `hard: true`.
- Topics: business/ops/data/IoT-adjacent utilities. AVOID every topic already used: LRU/TTL caches, slugify, duration parsing,
  moving average, invoices, reconcile, flatten, charger FSM, daily rollup, cache invalidation, meter billing, MQTT router,
  sensor errors, job-queue priority, modbus, window merge, expression eval, rate limiter/token bucket, ini parser, business
  days/hours, text wrap, stats-lite, word frequency, resample, alarms, intervals, phone numbers, csv stats, crc16, roman
  numerals, toposort/task graph, config merge, csv ledger, date ranges, cart coupons, csv delimiter, leave accrual, retry
  policy, sales report, shipping rates, template render, tz agenda, warehouses, inventory reserve, log window, order FSM,
  pagination, payroll overtime, roster dedupe, route graph, semver, shift schedule, unit convert, BOM explode, cron, kv diff,
  money split, room booking, slug ids, table format, and the code_blind4 topics: amortization, budget-variance, callcenter, cost-layers, depreciation, fuel-log, fx-table, proration, tax-bands, timesheet, gptrack, barcode-check, fixedwidth, grid-regions, org-chart, version-vector, firmware-rollout, subnet-alloc, acceslog-stats, recipe-scale, loyalty-tiers, parking-grace, exam-weights, fleet-maintenance, csv-export-columns, notify-throttle, price-breaks, room-usage, recipe-scaling, sla-pauses, seriescodec, seatmap, journal, pickpath, idcodes, handover, tsgaps, commission, mdtable, skumatrix, and the code_blind5 topics: daycount-interest, ar-aging, rebalance, orderbook, oncall-rotation, lpt-machines, reorder-point, payment-terms, burndown, pallet-load, bitfield, ihex, slip-frame, srt-shift, query-string, pallet-pack, deadband, ringbuf, ical-fold, dmcoords, tip-pool, vendor-scorecard, library-loans, ticket-assign, returnrma, npsurvey, pii-mask, mail-audience, cohort-retention, car-rental, hashring, binpack, geofence, fiscalcal, miniindex, jsonpath, schemalite, kmerge, wrr, linediff, and the code_blind6 topics: gift-cards, markdown-ladder, expense-limits, npv-irr, cash-rounding, vat-breakdown, exp-smoothing, price-effective, mrr-bridge, inventory-turnover, ndjson-batch, calib-table, delivery-eta, fefo-lots, human-size, int-ranges, mac-addr, nmea-rmc, seq-loss, vn-number-words, habit-streaks, approval-chain, feature-flags, rbac-wildcards, league-table, elo-ratings, irrigation-plan, cell-refs, changelog-gen, ranked-ballots, abc-pareto, sessionize, funnel, fuzzy-match, cash-change, bracket, table-join, basket-rules, peaks, md-toc, and the code_blind7 topics: petty-cash, coa-rollup, asset-tags, service-awards, headcount, encumbrance, req-consolidate, benefit-wait, contract-renewal, po-amend, ipv6-compress, base32-codec, hexdump, tlv-packets, heartbeat-monitor, battery-soc, http-headers, url-resolve, log-levels, clock-offset, blackjack-target, clasattendance, claswaitlist, clinic-queue, course-prereq, dice-yacht, leitner-cards, quiz-grading, timetable-clash, vaccine-schedule, hull, rle, unionfind, anagram, argsplit, sparse, mstforest, rrsched, rectunion, substr.
- Each id is unique and starts with your prefix (see your assignment).
- Validate with: `cd bench/code_blind8 && nice -n 10 python3 validate.py --tasks parts/<part>.jsonl --tmp /tmp/claude-1000`
  Every row must end with status OK. Fix and re-run until it does.
- Do not run any other heavy computation. Do not touch files outside `bench/code_blind8/`.
- Finally write `parts/<part>_notes.md`: one table row per task (id, type, difficulty E/M/H, hard, #tests, seed-fails, TRAP or edge).
