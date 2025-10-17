# Trading Algorithm Domain Rules

**Version**: v1.0.0
**Purpose**: Enforceable constraints for trading algorithm development
**Context**: IMM futures trading with focus on data integrity and statistical rigor

---

## 1. Timestamps & Market Data

### Rule 1.1: All timestamps must be timezone-aware
- **Requirement**: Use `pd.Timestamp` with explicit timezone (UTC preferred)
- **Forbidden**: Naive datetimes, Unix timestamps as floats, "end of day" without timezone
- **Test**: `assert df.index.tz is not None`
- **Example**:
  ```python
  # ✅ GOOD
  df.index = pd.to_datetime(df.index, utc=True)

  # ❌ BAD
  df.index = pd.to_datetime(df.index)  # Naive datetime
  ```

### Rule 1.2: Price data must be float64
- **Requirement**: All price/OHLCV columns stored as `float64`
- **Forbidden**: `float32` (precision loss), `int` (can't handle fractional prices)
- **Test**: `assert df['close'].dtype == np.float64`
- **Rationale**: Financial calculations (returns, volatility) accumulate rounding errors with float32

### Rule 1.3: Missing data must be explicit NaN
- **Requirement**: Use `np.nan` for missing values
- **Forbidden**: Zero as sentinel, `-999`, empty string
- **Test**: `assert df.isna().sum().sum() >= 0`  # NaNs allowed
- **Example**:
  ```python
  # ✅ GOOD
  df.loc[df['volume'] == 0, 'vwap'] = np.nan

  # ❌ BAD
  df.loc[df['volume'] == 0, 'vwap'] = 0  # Zero is a valid price!
  ```

### Rule 1.4: Expiry/roll handling (IMM futures convention)

**Expiry rule**:
- Futures expire on the **Monday before the third Wednesday** of March, June, September, December
- Expiring contract trades until **Monday's settlement price**

**Roll rule**:
- Generic contracts roll on the **Tuesday before the third Wednesday** of March, June, September, December
- On roll day, the entire curve shifts:
  - Front contract (cm1) drops off (expired)
  - All remaining contracts shift forward: cm2→cm1, cm3→cm2, etc.
  - New back contract is added at cm{N} where N = curve length

**Position management**:
- **Close expiring position**: Monday at settlement price (cm1)
- **Open new back position**: Tuesday at close price (cm{N}, the newly added back contract)

**Example: June 2025 roll with 20-contract curve**

| Date | Day | Event | cm1 | cm2 | cm3 | ... | cm19 | cm20 |
|------|-----|-------|-----|-----|-----|-----|------|------|
| Jun 13 (Fri) | Before expiry | Normal trading | Jun25 | Sep25 | Dec25 | ... | Dec29 | Mar30 |
| Jun 16 (Mon) | **Expiry** | Jun25 expires EOD | Jun25 | Sep25 | Dec25 | ... | Dec29 | Mar30 |
| Jun 17 (Tue) | **Roll** | Curve shifts | Sep25 | Dec25 | Mar26 | ... | Mar30 | **Jun30** |

**Position actions**:
1. Monday (Jun 16): Close Jun25 (cm1) at Monday's settlement price
2. Tuesday (Jun 17): Open Jun30 (cm20) at Tuesday's close price

**Reference implementation**: See `src/utils/roll_dates.py`

**Test**: Verify roll dates and contract mappings in `tests/fixtures/imm_rolls_2000_2030.csv`

---

## 2. Backtesting & Model Evaluation

### Rule 2.1: No look-ahead bias
- **Requirement**: `data[t]` can only reference `data[:t]` (past and present, not future)
- **Test**: Manual review; no automated check (careful code review in PLAN phase)
- **Example**:
  ```python
  # ✅ GOOD
  returns['signal'] = returns['close'].shift(1).rolling(20).mean()  # Yesterday's MA

  # ❌ BAD
  returns['signal'] = returns['close'].rolling(20).mean()  # Includes today's close!
  ```

### Rule 2.2: Train/val/test splits must respect time ordering
- **Requirement**: Train < Val < Test (no shuffling)
- **Test**: `assert train.index.max() < val.index.min() < test.index.min()`
- **Example**:
  ```python
  # ✅ GOOD
  train = df.loc['2020':'2022']
  val = df.loc['2023']
  test = df.loc['2024']

  # ❌ BAD
  from sklearn.model_selection import train_test_split
  train, test = train_test_split(df, shuffle=True)  # Destroys time structure!
  ```

### Rule 2.3: Monte Carlo sims must pin RNG seeds
- **Requirement**: Set `np.random.seed()` or `rng = np.random.default_rng(seed=42)`
- **Document**: Seed value in test docstring
- **Test**: Run same sim 2x; assert outputs are identical
- **Example**:
  ```python
  # ✅ GOOD
  def test_monte_carlo():
      """Test MC convergence. Seed=42 for reproducibility."""
      rng = np.random.default_rng(seed=42)
      paths = simulate(rng=rng, n=1000)
      assert paths.shape == (1000, 252)

  # ❌ BAD
  def test_monte_carlo():
      paths = simulate(n=1000)  # Non-reproducible!
  ```

### Rule 2.4: Performance metrics must include transaction costs
- **Requirement**: Sharpe ratio, returns calculations include slippage + commission
- **Default**: 0.1% slippage + 0.01 bps commission (override in config if needed)
- **Test**: Verify `backtest.transactions` has `cost` column
- **Example**:
  ```python
  # ✅ GOOD
  gross_returns = portfolio_value.pct_change()
  costs = trades.abs() * 0.001  # 0.1% slippage
  net_returns = gross_returns - costs

  # ❌ BAD
  sharpe = returns.mean() / returns.std()  # Ignores costs!
  ```

---

## 3. Code Quality (Trading-Specific)

### Rule 3.1: Vectorized operations over loops
- **Requirement**: Use pandas/numpy vectorization; avoid Python `for` loops over DataFrames
- **Exception**: Complex logic where vectorization is unreadable (document why)
- **Test**: No loops in hot paths (flag in code review)
- **Example**:
  ```python
  # ✅ GOOD
  df['returns'] = df['close'].pct_change()

  # ❌ BAD
  returns = []
  for i in range(1, len(df)):
      returns.append((df['close'].iloc[i] - df['close'].iloc[i-1]) / df['close'].iloc[i-1])
  ```

### Rule 3.2: No in-place DataFrame mutations
- **Requirement**: Use `.copy()` before modifying DataFrames
- **Rationale**: Prevents SettingWithCopyWarning; makes data flow explicit
- **Test**: Enable `pd.options.mode.chained_assignment = 'raise'` in tests
- **Example**:
  ```python
  # ✅ GOOD
  df_filtered = df[df['volume'] > 1000].copy()
  df_filtered['vwap'] = (df_filtered['close'] * df_filtered['volume']).sum() / df_filtered['volume'].sum()

  # ❌ BAD
  df_filtered = df[df['volume'] > 1000]
  df_filtered['vwap'] = ...  # SettingWithCopyWarning!
  ```

### Rule 3.3: Numerical comparisons must use tolerances
- **Requirement**: Use `np.allclose(a, b, rtol=1e-5)` or `math.isclose()`
- **Forbidden**: `a == b` for floats
- **Test**: Ruff rule `E711` catches some cases
- **Example**:
  ```python
  # ✅ GOOD
  assert np.allclose(portfolio_value, 100000, rtol=1e-5)

  # ❌ BAD
  assert portfolio_value == 100000  # Fails due to floating point error!
  ```

### Rule 3.4: DataFrame columns must be validated
- **Requirement**: Assert expected columns exist before processing
- **Test**: Every data loader must check `required_columns ⊆ df.columns`
- **Example**:
  ```python
  # ✅ GOOD
  def load_ohlcv(path: Path) -> pd.DataFrame:
      df = pd.read_csv(path)
      required = {'open', 'high', 'low', 'close', 'volume'}
      missing = required - set(df.columns)
      if missing:
          raise ValueError(f"Missing columns: {missing}")
      return df

  # ❌ BAD
  def load_ohlcv(path):
      return pd.read_csv(path)  # Silently fails if columns missing!
  ```

---

## 4. Testing Requirements

### Rule 4.1: Every data loader must have a fixture test
- **Requirement**: Test with known CSV in `tests/fixtures/`
- **Test**: Verify shape, dtypes, index type
- **Example**:
  ```python
  # tests/test_loaders.py
  def test_load_ohlcv():
      df = load_ohlcv(Path("tests/fixtures/sample_ohlcv.csv"))
      assert df.shape == (252, 5)  # 1 year daily data
      assert df.index.tz == timezone.utc
      assert df['close'].dtype == np.float64
  ```

### Rule 4.2: Backtest tests must include edge cases
- **Requirement**: Test zero-volume days, missing data, roll dates
- **Fixtures**: `tests/fixtures/edge_cases/zero_volume.csv`, etc.
- **Example**:
  ```python
  def test_backtest_handles_zero_volume():
      df = load_ohlcv("tests/fixtures/edge_cases/zero_volume.csv")
      result = run_backtest(df)
      assert result['trades'].empty  # Should not trade on zero volume
  ```

### Rule 4.3: Performance tests for large datasets
- **Requirement**: If processing >10k rows, add benchmark test
- **Threshold**: Must complete in <1s for 10k rows
- **Example**:
  ```python
  def test_compute_indicators_performance():
      df = generate_sample_data(n=10_000)
      start = time.perf_counter()
      compute_indicators(df)
      elapsed = time.perf_counter() - start
      assert elapsed < 1.0, f"Too slow: {elapsed:.2f}s"
  ```

---

## 5. Error Handling

### Rule 5.1: Explicit error messages
- **Requirement**: Errors must include context (ticker, date range, file path)
- **Forbidden**: `raise ValueError("Invalid data")`
- **Example**:
  ```python
  # ✅ GOOD
  if df.empty:
      raise ValueError(
          f"No data loaded for {ticker} in range {start_date} to {end_date}. "
          f"Check if file exists: {data_path}"
      )

  # ❌ BAD
  if df.empty:
      raise ValueError("No data")
  ```

### Rule 5.2: Fail fast on bad configuration
- **Requirement**: Validate config at startup (before heavy computation)
- **Test**: Smoke test with invalid config must raise immediately
- **Example**:
  ```python
  # ✅ GOOD
  def validate_config(cfg: dict):
      if cfg['lookback'] < 1:
          raise ValueError(f"lookback must be ≥1, got {cfg['lookback']}")
      if cfg['start_date'] >= cfg['end_date']:
          raise ValueError("start_date must be < end_date")

  # Called before any data loading
  validate_config(config)
  ```

---

## 6. Dependencies & Compatibility

### Rule 6.1: Pin critical dependencies
- **Requirement**: `pandas`, `numpy`, `scipy` pinned to minor version
- **Rationale**: Breaking changes in pandas 2.0, numpy 2.0
- **Example** (pyproject.toml):
  ```toml
  dependencies = [
      "pandas>=2.0,<2.1",
      "numpy>=1.24,<1.25",
  ]
  ```

### Rule 6.2: No beta/alpha packages in production
- **Requirement**: All deps must be stable releases (no `-alpha`, `-beta`)
- **Exception**: Development deps (pytest-cov, etc.) can be pre-release
- **Test**: CI checks for pre-release versions

---

## Summary: Testable Checklist

When reviewing code (VERIFY phase), check:

**Data Integrity**:
- [ ] All timestamps have timezone (`df.index.tz is not None`)
- [ ] Price columns are float64 (`df['close'].dtype == np.float64`)
- [ ] Missing data is NaN, not zero
- [ ] Required columns validated in loaders

**Backtesting**:
- [ ] No look-ahead bias (manual review)
- [ ] Train/test splits are time-ordered
- [ ] RNG seeds pinned in tests
- [ ] Transaction costs included in metrics

**Code Quality**:
- [ ] Vectorized operations (no DataFrame loops)
- [ ] DataFrame mutations use `.copy()`
- [ ] Numerical comparisons use `np.allclose()`
- [ ] Error messages include context

**Roll Handling**:
- [ ] Roll dates calculated via `get_roll_date()` from `src/utils/roll_dates.py`
- [ ] Generic contracts mapped correctly for given date
- [ ] Position closes Monday at settlement, opens Tuesday at close

**Testing**:
- [ ] Every loader has fixture test
- [ ] Edge cases tested (zero volume, missing data, rolls)
- [ ] Performance benchmarks for >10k row operations

---

**Version**: v1.0.0
**Last updated**: 2025-01-15
**Owned by**: Quant team
