# Rules Pack Migration Guide

This document describes how to upgrade projects from one version of rules-pack to another.

---

## Current Version: v1.0.0

Initial release with:
- Quality rules (linting, typing, testing, reproducibility)
- Context management rules (budget allocation, compaction strategies)
- Domain rules (IMM futures, backtesting, data integrity)

---

## Version History

### v1.0.0 (2025-01-15) - Initial Release

**New Rules**:
- quality.md: Code quality standards for trading algorithm development
- context.md: Context budget management for Claude workflows
- domain.md: Trading-specific rules (IMM rolls, backtesting, data integrity)

**Reference Implementation**:
- `src/utils/roll_dates.py`: IMM expiry/roll date calculations

**Test Fixtures**:
- `tests/fixtures/imm_rolls_2000_2030.csv`: Pre-computed roll schedule

**How to adopt**:
```bash
# New project from template
python scripts/newproj.py my-strategy

# Existing project
cd my-existing-project
git submodule add https://github.com/youruser/rules-pack .cursor/rules-pack
cd .cursor && ln -s rules-pack/cursor/rules rules && cd ..
git add .cursor
git commit -m "chore: add rules-pack v1.0.0"
```

---

## Future Migrations

### Upgrading from v1.x to v2.x (when available)

**Before upgrading**:
1. Review CHANGELOG in rules-pack repo
2. Check for breaking changes
3. Run tests to establish baseline

**Migration steps**:
```bash
# Update submodule to v2.0.0
cd .cursor/rules-pack
git fetch --tags
git checkout v2.0.0
cd ../..

# Run migration script (if provided)
python .cursor/rules-pack/scripts/migrate_v1_to_v2.py

# Test
make check
make test-full

# Commit
git add .cursor/rules-pack
git commit -m "chore: upgrade rules-pack to v2.0.0"
```

---

## Rolling Back

If migration causes issues:

```bash
# Revert to previous version
cd .cursor/rules-pack
git checkout v1.0.0
cd ../..

# Revert any migration changes
git checkout -- .

# Test
make check test
```

---

## Version Compatibility

| Project Created | Compatible Rules Versions | Notes |
|-----------------|---------------------------|-------|
| 2025-01+ | v1.x | Initial stable release |

---

## Getting Help

- **Breaking changes**: See CHANGELOG in rules-pack repo
- **Migration scripts**: Check `rules-pack/scripts/migrate_*.py`
- **Issues**: Open issue in rules-pack repo

---

**Maintained by**: Quant team
**Last updated**: 2025-01-15
