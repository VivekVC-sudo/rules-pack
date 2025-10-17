# Code Quality Rules

**Version**: v1.0.0
**Purpose**: Enforceable standards for trading algorithm development
**Context**: Research-driven trading strategies with emphasis on statistical rigor

---

## 1. Linting & Type Checking

### Rule 1.1: Ruff must pass with zero errors
- **Tool**: `ruff check .`
- **Config**: See pyproject.toml for pandas-vet rules
- **Enforcement**: CI must run ruff; PRs blocked on failure
- **Exceptions**: Use `# noqa: <code>` with justification comment

### Rule 1.2: MyPy must pass for critical modules
- **Tool**: `mypy .`
- **Requirement**: Strict typing for production modules (src/loaders/, src/backtest/, src/stats/)
- **Config**:
  ```toml
  [tool.mypy]
  strict = false
  check_untyped_defs = true
  warn_return_any = true

  [[tool.mypy.overrides]]
  module = ["src.loaders.*", "src.backtest.*", "src.stats.*"]
  disallow_untyped_defs = true
  ```
- **Rationale**: Fast iteration in exploratory code, strict types where correctness matters

### Rule 1.3: All public functions must have type hints
- **Requirement**: Function signature includes types for params and return
- **Example**:
  ```python
  # ✅ GOOD
  def compute_sharpe(returns: pd.Series, periods: int = 252) -> float:
      ...

  # ❌ BAD
  def compute_sharpe(returns, periods=252):
      ...
  ```

---

## 2. Testing

### Rule 2.1: All public APIs must have tests
- **Requirement**: Every public function/class has at least 1 test
- **Location**: `tests/test_<module>.py`
- **Naming**: `test_<function>_<scenario>()`
- **Example**: `def test_load_data_with_missing_values():`

### Rule 2.2: Tests must be deterministic
- **Requirement**: Tests pass consistently (no flakiness)
- **For randomness**: Pin seeds with docstring documentation
  ```python
  def test_monte_carlo_convergence():
      """Test MC convergence. Uses seed=42 for reproducibility."""
      np.random.seed(42)
      random.seed(42)
      ...
  ```
- **For dates**: Use fixed dates, not `datetime.now()`
- **For external APIs**: Use fixtures/mocks

### Rule 2.3: Tests must be fast
- **Requirement**: Unit tests complete in <1s each
- **For slow tests**: Mark with `@pytest.mark.slow`
  ```python
  @pytest.mark.slow
  def test_full_backtest_2000_2024():
      """Full historical backtest (takes ~30s)"""
      ...
  ```
- **CI**: Run fast tests on every PR; slow tests nightly

### Rule 2.4: Coverage requirements (tiered by module)
- **Overall project**: ≥60%
- **Critical modules** (src/loaders/, src/backtest/, src/stats/): ≥90%
- **Exploratory code** (notebooks/, scripts/): No minimum
- **Enforcement**:
  ```bash
  pytest --cov=src --cov-report=term --cov-fail-under=60
  pytest --cov=src/backtest --cov-fail-under=90
  ```

### Rule 2.5: Data integrity tests for all loaders
- **Requirement**: Every data loader must have test with realistic fixture
- **Checks**:
  - Shape (n_rows, n_cols)
  - Dtypes (float64 for prices, datetime64 for timestamps)
  - No NaN in critical columns (close, volume)
  - Monotonic increasing timestamps
  - Realistic value ranges (no negative prices, volume ≥ 0)
- **Example**:
  ```python
  def test_load_euribor_futures():
      df = load_euribor_futures("tests/fixtures/euribor_sample.csv")
      assert df.shape[0] > 0, "Empty dataframe"
      assert df.index.is_monotonic_increasing, "Timestamps not sorted"
      assert (df['close'] > 0).all(), "Negative prices found"
      assert df['close'].dtype == np.float64
  ```

### Rule 2.6: Statistical tests must include negative controls
- **Requirement**: For every statistical test, verify it detects known-bad data
- **Example**:
  ```python
  def test_sharpe_with_zero_returns():
      """Verify Sharpe returns 0 or NaN for all-zero returns"""
      returns = pd.Series([0.0] * 100)
      sharpe = compute_sharpe(returns)
      assert sharpe == 0.0 or np.isnan(sharpe)

  def test_autocorrelation_with_white_noise():
      """Verify autocorrelation test doesn't find patterns in noise"""
      np.random.seed(42)
      noise = pd.Series(np.random.randn(1000))
      result = test_autocorrelation(noise)
      assert result['p_value'] > 0.05, "False positive on white noise"
  ```

---

## 3. Code Structure

### Rule 3.1: Function length limits (context-dependent)
- **Exploration code** (notebooks/, scripts/): ≤100 lines (document sections)
- **Production modules** (src/): ≤50 lines
- **Core utilities** (src/backtest/, src/stats/): ≤30 lines
- **Exception**: Statistical procedures with inherent sequential steps
  ```python
  def bootstrap_sharpe_ci(returns: pd.Series, n_iterations: int = 1000) -> tuple:
      """Compute bootstrapped confidence interval for Sharpe ratio.

      Long function justified because bootstrap has 10 sequential steps.
      """
      # ... 80 lines of bootstrap logic is acceptable
  ```

### Rule 3.2: Avoid deep nesting
- **Requirement**: ≤3 levels of indentation
- **Solution**: Early returns or helper functions
- **Example**:
  ```python
  # ✅ GOOD
  def process(data):
      if not data:
          return None
      if data.empty:
          return pd.DataFrame()
      return transform(data)
  ```

### Rule 3.3: Magic numbers must be named constants
- **Requirement**: No unexplained numeric literals
- **Example**:
  ```python
  # ✅ GOOD
  TRADING_DAYS_PER_YEAR = 252
  sharpe = mean_return / std_return * np.sqrt(TRADING_DAYS_PER_YEAR)

  # ❌ BAD
  sharpe = mean_return / std_return * np.sqrt(252)
  ```

### Rule 3.4: No hardcoded file paths
- **Forbidden**: Absolute paths specific to one machine
- **Required**: Use Path objects + environment variables
- **Example**:
  ```python
  # ✅ GOOD
  from pathlib import Path
  DATA_DIR = Path(os.getenv("DATA_DIR", "data/"))
  df = pd.read_csv(DATA_DIR / "euribor.csv")

  # ❌ BAD
  df = pd.read_csv("C:/Users/you/data/euribor.csv")
  ```

---

## 4. Documentation

### Rule 4.1: All public functions must have docstrings
- **Format**: Google-style docstrings
- **Required sections**: Args, Returns, Raises (if applicable)
- **Example**:
  ```python
  def load_generic_contracts(path: Path, n_contracts: int) -> pd.DataFrame:
      """Load generic contract data from CSV.

      Args:
          path: Path to CSV with generic contract columns (e.g., FEIcm1, FEIcm2)
          n_contracts: Expected number of contracts in curve

      Returns:
          DataFrame with DatetimeIndex and generic contract columns

      Raises:
          FileNotFoundError: If path does not exist
          ValueError: If required columns missing or count mismatch
      """
  ```

### Rule 4.2: Complex logic must have inline comments (focus on "why")
- **Example**:
  ```python
  # ✅ GOOD
  # Use expanding window to avoid look-ahead bias during backtest
  signals = returns.expanding().mean()

  # ❌ BAD
  # Calculate mean
  signals = returns.expanding().mean()
  ```

### Rule 4.3: Notebooks must document research decisions
- **Required sections**:
  - **Hypothesis**: What are you testing?
  - **Data**: CSV files, date ranges, preprocessing
  - **Method**: Algorithm/test/approach
  - **Results**: Summary stats, plots
  - **Conclusion**: Support/reject hypothesis? Next steps?
- **Example**:
  ```markdown
  # Hypothesis
  5-day roll improves Sharpe vs 3-day roll

  # Data
  - euribor_futures_2020_2024.csv
  - Removed zero-volume days
  - Roll dates: tests/fixtures/imm_rolls_2020_2024.csv

  # Method
  1. Backtest with 5-day roll
  2. Backtest with 3-day roll
  3. Bootstrap 95% CI for Sharpe difference

  # Results
  | Roll | Sharpe | 95% CI |
  |------|--------|--------|
  | 5-day | 1.2 | [1.0, 1.4] |
  | 3-day | 0.9 | [0.7, 1.1] |

  # Conclusion
  5-day roll significantly better (p<0.05). Use going forward.
  Next: Test on UK Gilts data.
  ```

---

## 5. Error Handling

### Rule 5.1: Fail fast with explicit messages
- **Requirement**: Validate inputs at function entry; include context in errors
- **Format**: What failed + expected vs actual + file/ticker context
- **Example**:
  ```python
  def load_data(path: Path, ticker: str) -> pd.DataFrame:
      if not path.exists():
          raise FileNotFoundError(
              f"Data file not found for {ticker}: {path}. "
              f"Expected location: {path.parent}"
          )

      df = pd.read_csv(path)
      required = {'open', 'high', 'low', 'close', 'volume'}
      missing = required - set(df.columns)
      if missing:
          raise ValueError(
              f"Missing columns for {ticker} in {path}: {missing}. "
              f"Found: {df.columns.tolist()}"
          )
      return df
  ```

### Rule 5.2: Don't catch generic exceptions
- **Forbidden**: `except Exception:` or bare `except:`
- **Allowed**: Specific exceptions only
- **Example**:
  ```python
  # ✅ GOOD
  try:
      df = pd.read_csv(path)
  except FileNotFoundError:
      logger.warning(f"File not found: {path}, using empty DataFrame")
      df = pd.DataFrame()

  # ❌ BAD
  try:
      df = pd.read_csv(path)
  except Exception:  # Hides all errors!
      df = pd.DataFrame()
  ```

---

## 6. Version Control

### Rule 6.1: Pre-commit hooks (required)
- **Setup**: `uv run pre-commit install` or `make githooks`
- **Required hooks**:
  - `check-case-conflict`: Prevent filename case conflicts (Windows/Mac)
  - `check-merge-conflict`: Catch unresolved merge markers
  - `check-toml`: Validate pyproject.toml syntax
  - `check-yaml`: Validate YAML files
  - `end-of-file-fixer`: Ensure files end with newline
  - `trailing-whitespace`: Remove trailing whitespace
  - `ruff`: Python linter
  - `ruff-format`: Auto-format Python code
  - `nbstripout`: Clear notebook outputs
  - `detect-secrets`: Prevent committing secrets
- **Rationale**: Catch issues before CI, keep diffs clean

### Rule 6.2: No notebook outputs in git
- **Tool**: `nbstripout` in pre-commit hooks
- **Rationale**: Diffs unreadable with cell outputs

### Rule 6.3: No secrets in code
- **Forbidden**: API keys, passwords in source
- **Solution**: Environment variables or .env (gitignored)
- **Tool**: `detect-secrets` in pre-commit hooks

### Rule 6.4: Conventional Commits
- **Format**: `<type>(<scope>): <description>`
- **Types**: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`
- **Examples**:
  - `feat(loaders): add IMM roll-aware generic contract loader`
  - `fix(backtest): correct transaction cost in roll execution`
  - `test(stats): add negative control for Sharpe calculation`

---

## 7. Dependencies

### Rule 7.1: Pin dependencies to minor versions
- **Format**: `"pandas>=2.0,<2.1"` (allow patches, lock major.minor)
- **Lockfile**: Commit `uv.lock` for exact reproducibility
- **Example** (pyproject.toml):
  ```toml
  dependencies = [
      "pandas>=2.0,<2.1",
      "numpy>=1.24,<1.25",
      "scipy>=1.10,<1.11",
  ]
  ```

### Rule 7.2: No unused dependencies
- **Tool**: `deptry` to detect unused imports
- **Enforcement**: Clean up before merging PR

### Rule 7.3: No pre-release packages in production
- **Forbidden**: `-alpha`, `-beta`, `-rc` versions
- **Allowed**: Stable releases only
- **Exception**: Development dependencies (pytest-cov, ruff)

---

## 8. Reproducibility

### Rule 8.1: All results must be reproducible
- **Requirements**:
  1. Pin all random seeds (document in docstring/markdown)
  2. Pin data versions (commit CSV checksums or version tags)
  3. Pin dependencies (uv.lock committed)
  4. Document environment (Python version, OS in README)
- **Example**:
  ```python
  # At top of notebook/script
  import numpy as np
  import random

  SEED = 42
  np.random.seed(SEED)
  random.seed(SEED)

  # In markdown cell:
  # Environment:
  # - Python 3.11
  # - pandas 2.0.3
  # - Data: euribor_2024-01-15.csv (SHA256: abc123...)
  ```

### Rule 8.2: Performance claims require statistical evidence
- **Forbidden**: "Strategy has Sharpe 1.5" (could be lucky)
- **Required**: "Strategy has Sharpe 1.5 (95% CI: [1.2, 1.8], p<0.05 vs benchmark)"
- **Methods**:
  - Bootstrap confidence intervals (≥1000 iterations)
  - Permutation tests for comparisons
  - Walk-forward validation (not just in-sample)
- **Example**:
  ```python
  def test_strategy_sharpe_significance():
      """Verify strategy Sharpe is statistically > 0"""
      returns = run_backtest(strategy, data)
      sharpe = compute_sharpe(returns)
      ci_low, ci_high = bootstrap_sharpe_ci(returns, n=1000)

      assert sharpe > 0, f"Negative Sharpe: {sharpe}"
      assert ci_low > 0, f"CI includes zero: [{ci_low}, {ci_high}]"
  ```

---

## Summary Checklist

Before committing:

**Code Quality**:
- [ ] `ruff check .` passes
- [ ] `mypy .` passes for critical modules
- [ ] All public functions have type hints
- [ ] All public functions have docstrings
- [ ] No magic numbers (named constants)
- [ ] No hardcoded paths
- [ ] No secrets in code

**Testing**:
- [ ] `pytest -q` passes
- [ ] All loaders have data integrity tests
- [ ] Statistical tests have negative controls
- [ ] Coverage ≥60% overall, ≥90% critical modules

**Documentation**:
- [ ] Notebooks have hypothesis/data/method/results/conclusion
- [ ] Complex logic has "why" comments
- [ ] Random seeds documented

**Version Control**:
- [ ] Conventional Commit message
- [ ] Notebook outputs cleared
- [ ] Dependencies pinned

---

**Maintained by**: Quant team
**Last updated**: 2025-01-15
**Review cycle**: Quarterly
