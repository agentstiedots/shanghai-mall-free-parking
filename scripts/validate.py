#!/usr/bin/env python3
"""Validate the Shanghai mall free-parking open-data package."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

MALL_REQUIRED = [
    "mall_id", "mall_name", "aliases", "district", "address",
    "official_website", "official_wechat", "mall_type",
    "in_parking_dataset", "parking_dataset_names",
    "source_url", "source_name", "source_date", "checked_date", "notes",
]
POLICY_REQUIRED = [
    "id", "mall_id", "place_id", "mall_name", "district", "address",
    "policy_type", "condition", "free_duration", "applicable_time",
    "valid_from", "valid_until", "source_url", "source_name",
    "source_date", "checked_date", "status", "notes",
]
PLACE_REQUIRED = [
    "place_id", "place_name", "district", "address", "place_type",
    "in_parking_dataset", "reason", "source_url", "source_name", "checked_date",
]
STATUSES = {"有效", "待复核", "可能过期"}
POLICY_TYPES = {"消费免停", "会员免停", "积分兑换", "指定日期免停", "其他"}
MALL_TYPES = {"购物中心", "百货", "奥特莱斯", "商业街区", "其他"}


def load(path):
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise SystemExit(f"{path}: 顶层必须是数组")
    return data


def missing(row, fields):
    return [k for k in fields if k not in row]


def main():
    errors = []
    malls = load(DATA / "malls.json")
    policies = load(DATA / "parking_policies.json")
    places_path = DATA / "non_mall_places.json"
    places = load(places_path) if places_path.exists() else []

    mall_ids = set()
    for i, row in enumerate(malls):
        miss = missing(row, MALL_REQUIRED)
        if miss:
            errors.append(f"malls[{i}] 缺少字段: {', '.join(miss)}")
            continue
        mid = row["mall_id"]
        if not isinstance(mid, str) or not mid:
            errors.append(f"malls[{i}] mall_id 为空")
        elif mid in mall_ids:
            errors.append(f"重复 mall_id: {mid}")
        else:
            mall_ids.add(mid)
        if not row.get("mall_name"):
            errors.append(f"{mid} mall_name 为空")
        if row.get("mall_type") not in MALL_TYPES:
            errors.append(f"{mid} mall_type 不合法: {row.get('mall_type')}")
        if row.get("in_parking_dataset") not in {"是", "否"}:
            errors.append(f"{mid} in_parking_dataset 不合法: {row.get('in_parking_dataset')}")
        for key in ("aliases", "parking_dataset_names"):
            if not isinstance(row.get(key), list):
                errors.append(f"{mid} {key} 必须是数组")

    place_ids = set()
    for i, row in enumerate(places):
        miss = missing(row, PLACE_REQUIRED)
        if miss:
            errors.append(f"non_mall_places[{i}] 缺少字段: {', '.join(miss)}")
            continue
        pid = row["place_id"]
        if not pid:
            errors.append(f"non_mall_places[{i}] place_id 为空")
        elif pid in place_ids:
            errors.append(f"重复 place_id: {pid}")
        elif pid in mall_ids:
            errors.append(f"place_id 与 mall_id 冲突: {pid}")
        else:
            place_ids.add(pid)

    policy_ids = set()
    linked_mall = 0
    linked_place = 0
    for i, row in enumerate(policies):
        miss = missing(row, POLICY_REQUIRED)
        if miss:
            errors.append(f"parking_policies[{i}] 缺少字段: {', '.join(miss)}")
            continue
        pid = row["id"]
        if not pid:
            errors.append(f"parking_policies[{i}] id 为空")
        elif pid in policy_ids:
            errors.append(f"重复政策 id: {pid}")
        else:
            policy_ids.add(pid)
        if row.get("status") not in STATUSES:
            errors.append(f"{pid} status 不合法: {row.get('status')}")
        if row.get("policy_type") not in POLICY_TYPES:
            errors.append(f"{pid} policy_type 不合法: {row.get('policy_type')}")
        if not row.get("source_url"):
            errors.append(f"{pid} 缺少 source_url")
        if not row.get("checked_date"):
            errors.append(f"{pid} 缺少 checked_date")
        mall_id = row.get("mall_id") or ""
        place_id = row.get("place_id") or ""
        if mall_id and place_id:
            errors.append(f"{pid} 不能同时填写 mall_id 和 place_id")
        if mall_id:
            if mall_id not in mall_ids:
                errors.append(f"{pid} mall_id 不在商场名录中: {mall_id}")
            else:
                linked_mall += 1
        elif place_id:
            if place_id not in place_ids:
                errors.append(f"{pid} place_id 不在非商场地点中: {place_id}")
            else:
                linked_place += 1
        else:
            errors.append(f"{pid} 既没有 mall_id，也没有 place_id")

    if errors:
        print("校验失败")
        for e in errors:
            print("-", e)
        return 1

    print("校验通过")
    print(f"商场: {len(malls)}")
    print(f"非商场地点: {len(places)}")
    print(f"停车政策: {len(policies)}")
    print(f"关联到 mall_id 的政策: {linked_mall}")
    print(f"关联到 place_id 的政策: {linked_place}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
