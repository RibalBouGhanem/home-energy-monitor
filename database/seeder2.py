#!/usr/bin/env python3
"""
Seed December 2025 data:
- 10 rows per day per monitor
- monitors 1..10
- tables: energy_consumption, energy_production, environmental_data
"""

import argparse
import math
import os
import random
from datetime import date, datetime, time, timedelta

import mysql.connector


def daterange(d1: date, d2: date):
    """Inclusive date range."""
    cur = d1
    while cur <= d2:
        yield cur
        cur += timedelta(days=1)


def gen_timestamps(day: date, n: int) -> list[datetime]:
    """
    Create n unique timestamps within a given day.
    Uses minute-granularity to avoid accidental duplicates.
    """
    # 1440 minutes in a day
    minutes = sorted(random.sample(range(0, 24 * 60), n))
    return [datetime.combine(day, time(0, 0)) + timedelta(minutes=m) for m in minutes]


def solar_factor(ts: datetime) -> float:
    """
    0 at night, peaks around noon.
    Daylight assumed ~06:00 to ~18:00.
    """
    h = ts.hour + ts.minute / 60.0
    if h < 6 or h > 18:
        return 0.0
    # Map [6,18] -> [0, pi]
    x = (h - 6) / 12.0 * math.pi
    return max(0.0, math.sin(x))


def gen_consumption_w(ts: datetime, power_rating_w: float) -> float:
    """
    Simulated household demand in watts.
    Higher in morning/evening, lower late night.
    """
    h = ts.hour + ts.minute / 60.0

    # Two peaks: morning (~8) and evening (~20)
    morning = math.exp(-((h - 8) ** 2) / 10.0)
    evening = math.exp(-((h - 20) ** 2) / 10.0)

    # Build a value that lives under the rating most of the time
    base = 0.20 * power_rating_w                    # 20% baseline
    peaks = 0.70 * power_rating_w * (morning + evening)  # peaks can add up
    noise = random.uniform(-0.05 * power_rating_w, 0.05 * power_rating_w)

    val = base + peaks + noise

    # Hard clamp to [0, rating]
    val = max(0.0, min(power_rating_w, val))
    return round(val, 2)


def gen_production_w(ts: datetime, power_rating_w: float) -> float:
    """
    Simulated solar production (watts), based on daylight curve,
    capped by monitor-specific power rating.

    - Effective peak is 85% of rating
    - Hard cap at rating (never exceed)
    """
    sf = solar_factor(ts)

    # Nighttime: near-zero production
    if sf <= 0:
        return round(max(0.0, random.uniform(0, min(5.0, power_rating_w))), 2)

    effective_peak = 0.85 * power_rating_w

    # Add small noise, then clamp
    noise = random.uniform(-0.05 * power_rating_w, 0.05 * power_rating_w)
    val = sf * effective_peak + noise

    # Hard clamp to [0, rating]
    val = max(0.0, min(power_rating_w, val))
    return round(val, 2)

def gen_consumption_under_production(ts: datetime, power_rating_w: float, production_w: float) -> float:
    """
    Generate consumption, but always keep it <= production at that timestamp.
    This guarantees reserves don't clamp to 0 due to cons > prod.

    Note: if production_w is 0 (night), consumption becomes 0 as well.
    """
    raw = gen_consumption_w(ts, power_rating_w)

    # Keep consumption strictly under production (use 95% of prod as headroom)
    cap = max(0.0, 0.95 * float(production_w))

    val = min(raw, cap)

    # Hard clamp anyway
    val = max(0.0, min(power_rating_w, val))
    return round(val, 2)


def load_power_ratings(cur, max_monitor_id: int) -> dict[int, float]:
    """
    Loads solar_panel_config.Power_Rating into:
    { Monitor_ID: power_rating_w }
    Falls back to 500W if a monitor has no config row.
    """
    cur.execute(
        """
        SELECT Monitor_ID, Power_Rating
        FROM solar_panel_config
        WHERE Monitor_ID BETWEEN 1 AND %s
        """,
        (max_monitor_id,),
    )
    return {int(mid): float(pr) for (mid, pr) in cur.fetchall()}



def gen_environment(ts: datetime) -> tuple[int, float, float]:
    """
    Environmental fields:
    - Light_Intensity: 0..1023-ish (higher daytime)
    - Temperature: Celsius-ish
    - Humidity: percentage-ish
    """
    sf = solar_factor(ts)

    # Light intensity: low at night, high in day
    if sf <= 0:
        light = random.randint(0, 30)
    else:
        light = int(sf * random.uniform(700, 1023) + random.uniform(0, 50))
        light = max(0, min(1023, light))

    # Temperature: warmer in daytime
    temp = 16.0 + 9.0 * sf + random.uniform(-1.5, 1.5)
    temp = round(temp, 2)

    # Humidity: often inversely related to heat (simple sim)
    hum = 65.0 - 18.0 * sf + random.uniform(-5, 5)
    hum = round(max(15.0, min(95.0, hum)), 2)

    return light, temp, hum


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.getenv("DB_HOST", "localhost"))
    parser.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3306")))
    parser.add_argument("--user", default=os.getenv("DB_USER", "root"))
    parser.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    parser.add_argument("--database", default=os.getenv("DB_NAME", "company_energy_monitor"))

    parser.add_argument("--monitors", type=int, default=10, help="Last Monitor_ID (starts from 1)")
    parser.add_argument("--rows-per-day", type=int, default=10)

    parser.add_argument("--start", default="2025-12-01")
    parser.add_argument("--end", default="2025-12-31")

    parser.add_argument(
        "--truncate-range",
        action="store_true",
        help="Delete existing rows in the date range before inserting (for these 3 tables).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=202512,
        help="Random seed for repeatable data.",
    )

    args = parser.parse_args()

    random.seed(args.seed)

    start_d = date.fromisoformat(args.start)
    end_d = date.fromisoformat(args.end)

    conn = mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
    )
    conn.autocommit = False

    try:
        cur = conn.cursor()
        power_ratings = load_power_ratings(cur, args.monitors)


        if args.truncate_range:
            # Timestamp is a TIMESTAMP; compare by DATE(Timestamp)
            for table in ("energy_consumption", "energy_production", "environmental_data"):
                cur.execute(
                    f"""
                    DELETE FROM {table}
                    WHERE DATE(`Timestamp`) BETWEEN %s AND %s
                    """,
                    (start_d.isoformat(), end_d.isoformat()),
                )
            conn.commit()
            print(f"Deleted existing rows in range {start_d}..{end_d} (3 tables).")

        consumption_rows = []
        production_rows = []
        env_rows = []

        for d in daterange(start_d, end_d):
            for monitor_id in range(1, args.monitors + 1):
                ts_list = gen_timestamps(d, args.rows_per_day)
                for ts in ts_list:
                    # MySQL connector is fine with datetime objects
                    rating = power_ratings.get(monitor_id)
                    prod_w = gen_production_w(ts, rating)
                    cons_w = gen_consumption_under_production(ts, rating, prod_w)

                    production_rows.append((monitor_id, ts, prod_w))
                    consumption_rows.append((monitor_id, ts, cons_w))

                    light, temp, hum = gen_environment(ts)
                    env_rows.append(
                        (monitor_id, ts, light, temp, hum)
                    )

        # Batch insert
        cur.executemany(
            """
            INSERT INTO energy_consumption (Monitor_ID, `Timestamp`, Consumption_Value)
            VALUES (%s, %s, %s)
            """,
            consumption_rows,
        )
        cur.executemany(
            """
            INSERT INTO energy_production (Monitor_ID, `Timestamp`, Production_Value)
            VALUES (%s, %s, %s)
            """,
            production_rows,
        )
        cur.executemany(
            """
            INSERT INTO environmental_data (Monitor_ID, `Timestamp`, Light_Intensity, Temperature, Humidity)
            VALUES (%s, %s, %s, %s, %s)
            """,
            env_rows,
        )

        conn.commit()

        print("Done!")
        print(f"energy_consumption inserted: {len(consumption_rows)} rows")
        print(f"energy_production  inserted: {len(production_rows)} rows")
        print(f"environmental_data inserted: {len(env_rows)} rows")

    except Exception:
        conn.rollback()
        raise
    finally:
        try:
            cur.close()
        except Exception:
            pass
        conn.close()


if __name__ == "__main__":
    main()
