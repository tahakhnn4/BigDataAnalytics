"""Calendar features. Everything here is known before the day happens, so it cannot leak ridership.
Lunar dates are entered by hand for Khyber Pakhtunkhwa and carry the usual +/-1 day moon-sighting uncertainty."""
import numpy as np, pandas as pd
RAMADAN = [("2021-04-14", "2021-05-12"), ("2022-04-03", "2022-05-01"), ("2023-03-23", "2023-04-21")]
EID_FITR = ["2021-05-13", "2022-05-02", "2023-04-22"]
EID_ADHA = ["2021-07-21", "2022-07-10", "2023-06-29"]
ASHURA = ["2021-08-18", "2021-08-19", "2022-08-08", "2022-08-09", "2023-07-28", "2023-07-29"]
MILAD = ["2021-10-19", "2022-10-09", "2023-09-29"]
FIXED = ["02-05", "03-23", "05-01", "08-14", "12-25"]

def features(dates):
    d = pd.DatetimeIndex(dates); f = pd.DataFrame(index=d)
    f["dow"] = d.dayofweek; f["month"] = d.month
    f["is_sat"] = (d.dayofweek == 5).astype(int); f["is_sun"] = (d.dayofweek == 6).astype(int); f["is_fri"] = (d.dayofweek == 4).astype(int)
    doy = d.dayofyear.to_numpy() / 365.25
    for k in (1, 2): f[f"sin{k}"] = np.sin(2 * np.pi * k * doy); f[f"cos{k}"] = np.cos(2 * np.pi * k * doy)
    f["trend"] = (d - pd.Timestamp("2021-01-01")).days / 365.25
    f["ramadan"] = 0
    for a, b in RAMADAN: f.loc[(d >= a) & (d <= b), "ramadan"] = 1
    for name, days in (("eid_fitr", EID_FITR), ("eid_adha", EID_ADHA)):
        off = np.min([np.where(np.abs((d - pd.Timestamp(x)).days) <= 6, np.abs((d - pd.Timestamp(x)).days), 99) for x in days], axis=0)
        sgn = np.array([min(((x - pd.Timestamp(e)).days for e in days), key=abs) for x in d])
        f[name + "_day"] = (sgn == 0).astype(int); f[name + "_after"] = ((sgn >= 1) & (sgn <= 3)).astype(int); f[name + "_eve"] = ((sgn <= -1) & (sgn >= -2)).astype(int)
    f["holiday"] = (d.strftime("%m-%d").isin(FIXED) | d.isin(pd.to_datetime(MILAD))).astype(int)
    f["day_type"] = np.select([f.is_sun == 1, f.is_sat == 1], ["Sunday", "Saturday"], "Weekday")
    return f
