# Finance Data Health and Market Data

This first finance analytics slice adds deterministic, local dataframe functions under `backend/datasense_api/finance`.

## Validation

- `validate_market_data(df)`: required ticker/date/close fields, duplicate ticker-date observations, invalid dates, negative and non-finite prices, missing OHLC values, and impossible OHLC ranges.
- `validate_returns(returns)`: returns below -100%, infinite values and unusually large observations. The default review threshold is an absolute 100% move; this is a warning, not an automatic rejection.
- `check_trading_calendar(df, calendar)`: missing expected sessions, weekend observations and dates absent from the explicitly supplied exchange calendar.
- `detect_stale_prices(df, max_stale_days=3)`: unchanged closes spanning the configured number of calendar days.

Calendar validation requires an explicit calendar. DataSense does not assume that every market follows the same holiday schedule.

## Market-data transforms

- `build_security_master(df)`: normalises ticker, ISIN, currency, exchange and asset-class identifiers and rejects conflicting attributes for one ticker.
- `compute_returns(prices, method="simple")`: calculates per-ticker simple or log close-to-close returns. It sorts by date, rejects duplicate observations and does not forward-fill missing sessions.
- `filter_fundamentals_as_of(df, as_of)`: requires an `available_date` representing public availability. Fiscal period-end alone is not sufficient for point-in-time research.
- `convert_currency(df, fx_rates, target="USD")`: uses an exact-date FX table with base_currency, quote_currency, date and rate. Inverse rates are supported; carry-forward and interpolation are deliberately prohibited.

## Trust boundaries

All functions are deterministic and operate only on caller-supplied data. This slice does not fetch market data or fundamentals from an external vendor. A provider adapter will be a separate, explicitly configured integration. Validation reports flag questionable records; they do not silently repair data or claim that a dataset is investment-ready.
