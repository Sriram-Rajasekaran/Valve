"""Country sourcing concentration metrics (HHI, Top-3, Top-5 shares) on detail-only rows."""

from __future__ import annotations

import pandas as pd


def compute_concentration_metrics(
    df: pd.DataFrame,
    group_cols: list[str],
    entity_col: str = "cty_code",
    value_col: str = "gen_val_mo",
    summary_col: str = "is_summary_row",
    entity_type_col: str | None = "entity_type",
) -> pd.DataFrame:
    """Calculate HHI (sum of squared proportion shares), Top-3 and Top-5 shares.

    Strictly excludes summary/group/regional rows so only individual countries enter denominators.
    """
    work = df.copy()
    if summary_col in work.columns:
        work = work[~work[summary_col].astype(bool)]
    if entity_type_col and entity_type_col in work.columns:
        work = work[work[entity_type_col] == "individual_country"]

    # Exclude null/missing entity codes or negative/null values
    valid = work[work[entity_col].notna() & (work[entity_col].astype(str).str.strip() != "")]
    valid = valid[valid[value_col].notna() & (valid[value_col] >= 0)]

    rows = []
    for keys, grp in valid.groupby(group_cols, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        key_dict = dict(zip(group_cols, keys))
        by_ent = grp.groupby(entity_col, as_index=False)[value_col].sum()
        total = float(by_ent[value_col].sum())
        if total <= 0:
            rows.append({
                **key_dict,
                "total_individual_value": total,
                "active_entities": int((by_ent[value_col] > 0).sum()),
                "hhi": None,
                "top3_share": None,
                "top5_share": None,
                "top1_entity": "",
                "top1_share": None,
                "status": "zero_or_invalid_denominator",
            })
            continue
        by_ent = by_ent.sort_values(value_col, ascending=False).reset_index(drop=True)
        shares = by_ent[value_col] / total
        hhi = float((shares ** 2).sum())
        top3 = float(shares.head(3).sum())
        top5 = float(shares.head(5).sum())
        rows.append({
            **key_dict,
            "total_individual_value": total,
            "active_entities": int((by_ent[value_col] > 0).sum()),
            "hhi": hhi,
            "top3_share": top3,
            "top5_share": top5,
            "top1_entity": str(by_ent.loc[0, entity_col]),
            "top1_share": float(shares.iloc[0]),
            "status": "ok",
        })
    return pd.DataFrame(rows)
