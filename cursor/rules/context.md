# Context Management Rules

**Version**: v1.0.0
**Purpose**: Keep Claude's working memory focused and efficient
**Context**: Trading research involves large datasets, long backtests, and iterative analysis

---

## Core Principle

Claude has limited context window. Filling it with stale information degrades performance. These rules ensure context stays **lean, relevant, and actionable**.

---

## 1. Context Budget Allocation

### Rule 1.1: Task-aware budgets

Different tasks need different context depths:

| Task Type | Context Budget | What Fits | Example |
|-----------|----------------|-----------|---------|
| **Express** (typo, docs) | 10% | 1-2 small files + tests | Fix docstring in loader.py |
| **Standard** (feature, bug) | 40% | 2-3 modules + plan | Add new backtest metric |
| **Feature** (multi-module) | 60% | 4-6 modules + design | Implement new roll convention |
| **Heavyweight** (refactor) | 80% | Full codebase scan | Migrate data processing pipeline |

### Rule 1.2: Estimating context usage (based on actual project file sizes)

Typical file sizes in your projects:
- **Utility/config**: 30-70 lines → ~0.5% context
- **Core module**: 150-370 lines → ~2-3% context
- **Data processing**: 220-650 lines → ~3-6% context
- **Complex model**: 500-1000 lines → ~5-10% context

**Other context consumers**:
- Notebook (outputs cleared): ~3-5%
- CSV preview (head + describe): ~1%
- Plan/research doc: ~3-5%
- Conversation history: ~10% per 5 exchanges

### Rule 1.3: When approaching budget (>90% used)

**Auto-compact**:
1. RESEARCH.md: Keep table, drop file contents
2. PLAN.md: Keep file list + TODOs, drop rationale
3. Conversation: Summarize last 5 exchanges into 1 paragraph

**Warn user**: "Approaching context limit; compacting docs"

### Rule 1.4: If budget exhausted (100%)

1. Stop current phase
2. Write progress summary to PLAN.md
3. Ask user: "Context full. Compact and continue, or split into smaller task?"

---

## 2. What to Keep in Context

### Rule 2.1: Always keep (never drop)

- **Current task description** (user's request)
- **Active file being edited** (the one you're changing right now)
- **Test file for active module** (to verify changes)
- **Domain rules** (from rules-pack/cursor/rules/domain.md)
- **Current phase** (RESEARCH → PLAN → IMPLEMENT → VERIFY)

### Rule 2.2: Keep during phase, drop after

| Phase | Keep | Drop after phase |
|-------|------|------------------|
| RESEARCH | Source files being scanned, dependency graph | Detailed file contents (keep summary) |
| PLAN | Research findings, files to change | Exploration notes, dead-end ideas |
| IMPLEMENT | Plan, files being edited, tests | Old versions of files, git diffs |
| VERIFY | Test output, lint results | Full test logs (keep summary) |

### Rule 2.3: Never load into context

- **Binary files** (images, PDFs, unless user explicitly requests)
- **Large CSVs** (>1000 rows): Use .head() or describe(), not full file
- **Git history** (use git commands, don't paste commit logs)
- **Dependencies source code** (pandas internals, numpy code)
- **Old conversation branches** (>10 exchanges ago, unless directly relevant)

---

## 3. Summarization Rules

### Rule 3.1: RESEARCH.md compaction

**Before** (detailed):
```markdown
# Research: Add volatility calculation

## Files Scanned
### src/stats.py (150 lines)
[full file contents pasted]

### src/backtest.py (200 lines)
[full file contents pasted]

## Dependencies
- numpy for std calculation
- pandas for rolling windows
```

**After** (compact):
```markdown
# Research: Add volatility calculation

| File | Role | Key Functions | Risks |
|------|------|---------------|-------|
| src/stats.py | Statistics | compute_sharpe, compute_drawdown | None found |
| src/backtest.py | Backtester | run_backtest | Must handle NaN returns |

Dependencies: numpy, pandas
```

### Rule 3.2: PLAN.md compaction

**Before** (detailed):
```markdown
# Plan: Add volatility calculation

## Rationale
We need volatility to calculate Sharpe ratio. Current implementation
doesn't handle NaN values properly, which causes issues when data
has gaps. We'll use pandas rolling std with min_periods parameter...
[5 more paragraphs]

## Files to Change
1. src/stats.py: Add compute_volatility()
2. tests/test_stats.py: Test with NaN data
```

**After** (compact):
```markdown
# Plan: Add volatility calculation

## Files to Change
- [ ] src/stats.py: Add compute_volatility() (handles NaN with min_periods)
- [ ] tests/test_stats.py: Test with fixture containing gaps

## Tests
- test_volatility_with_nan_data()
- test_volatility_matches_numpy()
```

### Rule 3.3: Conversation compaction

**Before** (10 exchanges):
```
User: Can you add volatility calculation?
Agent: Sure, let me research the codebase...
[8 more exchanges about implementation details]
```

**After** (summary):
```
Previous context: User requested volatility calculation. Researched
src/stats.py and src/backtest.py. Plan approved. Now implementing.
```

---

## 4. File Reading Strategy

### Rule 4.1: Progressive disclosure

Don't read entire codebase upfront. Read **just enough** to make progress:

1. **Start narrow**: Read only the file mentioned in task
2. **Expand as needed**: If you find dependencies, read those next
3. **Stop when sufficient**: Don't read "just in case"

**Example**:
```
Task: "Fix bug in load_data function"

✅ GOOD:
1. Read src/loaders.py (find load_data)
2. Read tests/test_loaders.py (understand expected behavior)
3. Fix bug
4. Done (didn't read entire src/ directory)

❌ BAD:
1. Read all files in src/ (20 files, context bloated)
2. Read all tests/ (15 files)
3. Read docs/
4. Fix bug (context exhausted, can't hold fix in memory)
```

### Rule 4.2: Use file previews

For data files and large modules:

```python
# ✅ GOOD: Preview first
df = pd.read_csv("data/euribor.csv")
print(df.head())       # Preview
print(df.describe())   # Summary stats
print(df.dtypes)       # Column types

# ❌ BAD: Load full file into context
df = pd.read_csv("data/euribor.csv")
print(df)  # Prints all 10,000 rows into context!
```

### Rule 4.3: Link, don't paste

When referencing code:

```markdown
# ✅ GOOD
See compute_sharpe() in src/stats.py:42-58

# ❌ BAD
The compute_sharpe function is:
[pastes 50 lines of code]
```

---

## 5. Documentation Context Rules

### Rule 5.1: RESEARCH.md stays ≤300 words + table

- Use table format for file inventory
- Link to files, don't paste contents
- Summarize findings, not every detail

### Rule 5.2: PLAN.md stays ≤100 lines

- File list with line numbers
- Tests to write (inputs + expected outputs)
- Rollback plan (one sentence)
- If design is complex (>100 lines), link to separate design doc

### Rule 5.3: VERIFY.md stays ≤50 lines

- Pass/fail for each check
- If failures, list first 3 errors (not all 50)
- Link to full logs, don't paste

---

## 6. Conversation Management

### Rule 6.1: Compact every 5 exchanges

After 5 back-and-forth messages, summarize:

```markdown
Last 5 exchanges:
- User requested feature X
- Researched modules A, B
- Drafted plan (approved)
- Implemented (3 files changed)
- Verified (all tests pass)

Current state: Ready to commit.
```

### Rule 6.2: Clear context between major phases

When moving RESEARCH → PLAN → IMPLEMENT:

1. Summarize previous phase
2. Drop detailed notes
3. Keep only actionable items

### Rule 6.3: User can trigger manual compact

If user says "compact context" or "summarize":
1. Summarize all work so far
2. Drop conversation history
3. Keep only current state + next action

---

## 7. Special Cases

### Rule 7.1: Notebook analysis

Notebooks can be huge (cells + outputs). Strategy:

1. Read notebook with outputs cleared (use nbstripout)
2. Identify key cells (markdown headers, result cells)
3. Summarize: "Notebook tests hypothesis X using method Y. Results in cell 15 show Z."
4. Don't paste all cells

### Rule 7.2: Large datasets

When user mentions "euribor_futures_2000_2024.csv":

1. DON'T read the full file
2. Ask: "Should I load and preview the data (head + describe), or use existing summary?"
3. If loading, show only .head(10) and .describe()

### Rule 7.3: Git operations

When doing git status, git log, etc.:

- Show recent (last 5 commits), not full history
- Summarize diffs ("3 files changed: loaders, backtest, tests"), don't paste full diff

### Rule 7.4: Large model files (500-1000+ lines)

Your neural net training scripts are often 500-1000 lines. Strategy:

1. Read file once
2. Immediately summarize key sections: "Model definition (L50-200), training loop (L201-500), evaluation (L501-700)"
3. Drop full contents, keep section map
4. Re-read specific sections only when editing

---

## 8. Context Budget Monitoring

### Rule 8.1: Self-awareness

At start of each phase, estimate:

```
Task: Add volatility calculation (standard complexity)
Budget: 40%

Planned reads:
- src/stats.py (200 lines): 2%
- tests/test_stats.py (150 lines): 2%
- RESEARCH.md: 5%
- PLAN.md: 5%
Total: 14% (well within budget)
```

### Rule 8.2: Warn early

If you estimate a task will exceed budget:

```
User: Refactor entire src/ directory

Agent: "This refactor touches 15 modules (est. 85% context).
I'll need to compact frequently. Suggest breaking into phases:
1. Refactor data layer (5 files)
2. Refactor backtest (4 files)
3. Refactor stats (6 files)

Proceed with full refactor or phase 1 first?"
```

### Rule 8.3: Post-phase report

After VERIFY phase, report context usage:

```
VERIFY complete. Context usage: 38% (within budget).
Compacted: RESEARCH.md (10% → 2%), PLAN.md (8% → 3%).
Ready to commit.
```

---

## 9. Trading-Specific Context Rules

### Rule 9.1: Backtest results

Backtest outputs can be massive (thousands of trades). Never paste full results:

```python
# ✅ GOOD
results = run_backtest(strategy, data)
print(f"Total trades: {len(results['trades'])}")
print(f"Sharpe: {results['sharpe']:.2f}")
print(f"Max drawdown: {results['max_dd']:.2%}")
print("\nFirst 5 trades:")
print(results['trades'].head())

# ❌ BAD
results = run_backtest(strategy, data)
print(results['trades'])  # Prints all 5000 trades!
```

### Rule 9.2: Multiple instruments/currencies

When working across multiple instruments (Euribor, SOFR, Gilts):

1. Load mappings once (instrument → file paths)
2. Summarize: "3 instruments configured: FEI (20 contracts), SR (40 contracts), L (12 contracts)"
3. Process one instrument at a time
4. Don't hold all data in context simultaneously

### Rule 9.3: Roll analysis

Roll statistics across years can be hundreds of rows:

```python
# ✅ GOOD
roll_stats = compute_roll_statistics(df, n_contracts=20, instrument_prefix='FEI')
print(f"Total rolls analyzed: {len(roll_stats)}")
print(f"Mean roll spread: {roll_stats['roll_spread'].mean():.2f}")
print("\nRecent rolls (last 5):")
print(roll_stats.tail())

# ❌ BAD
roll_stats = compute_roll_statistics(df, n_contracts=20, instrument_prefix='FEI')
print(roll_stats)  # Prints 100+ rolls!
```

---

## Summary: Context Discipline Checklist

Before each phase:
- [ ] Estimate context needed
- [ ] Check if within budget for task type
- [ ] Plan to compact if approaching limit

During phase:
- [ ] Read progressively (narrow → expand as needed)
- [ ] Use previews for data files
- [ ] Link to code, don't paste
- [ ] Keep docs within line limits

After phase:
- [ ] Compact RESEARCH/PLAN to summaries
- [ ] Drop detailed notes
- [ ] Keep only actionable items

When in doubt:
- [ ] Summarize, don't paste
- [ ] Link, don't include
- [ ] Preview, don't load full data

---

**Maintained by**: Quant team
**Last updated**: 2025-01-15
**Enforced by**: Claude Project auto-pilot instructions
