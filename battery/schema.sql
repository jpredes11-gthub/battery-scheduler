CREATE TABLE IF NOT EXISTS day_ahead_prices (
    zone          TEXT          NOT NULL,
    -- Start of the hour. TIMESTAMPTZ stores one exact moment, so the repeated
    -- 1 AM hour on the day clocks go back becomes two separate rows.
    hour_start    TIMESTAMPTZ   NOT NULL,
    price_per_mwh NUMERIC(10,2) NOT NULL,
    -- One price per zone per hour. Also makes "one zone, one day" queries fast.
    PRIMARY KEY (zone, hour_start)
);
