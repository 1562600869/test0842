#!/usr/bin/env python3
import sys
import json
import os
import calendar
from datetime import datetime, timedelta

DATA_PATH = os.path.expanduser("~/.fishtank.json")


def load_data():
    if not os.path.exists(DATA_PATH):
        return {"tanks": [], "next_id": 1}
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def find_tank(data, tank_id):
    for t in data["tanks"]:
        if t["id"] == tank_id:
            return t
    return None


def cmd_add(args):
    data = load_data()
    name = args[0]
    liters = 0
    watts = 0
    i = 1
    while i < len(args):
        if args[i] == "--liters" and i + 1 < len(args):
            liters = float(args[i + 1])
            i += 2
        elif args[i] == "--watts" and i + 1 < len(args):
            watts = float(args[i + 1])
            i += 2
        else:
            i += 1
    tank_id = data["next_id"]
    data["next_id"] += 1
    tank = {
        "id": tank_id,
        "name": name,
        "liters": liters,
        "watts": watts,
        "water_changes": [],
        "doses": [],
    }
    data["tanks"].append(tank)
    save_data(data)
    kwh_per_month = watts * 24 * 30 / 1000
    print(f"已添加鱼缸: [{tank_id}] {name}")
    print(f"  容量: {liters}L | 功率: {watts}W | 月耗电: {kwh_per_month:.1f} kWh")


def cmd_water_change(args):
    tank_id = int(args[0])
    date = None
    percent = 0
    additive = ""
    i = 1
    while i < len(args):
        if args[i] == "--date" and i + 1 < len(args):
            date = args[i + 1]
            i += 2
        elif args[i] == "--percent" and i + 1 < len(args):
            percent = int(args[i + 1])
            i += 2
        elif args[i] == "--additive" and i + 1 < len(args):
            additive = args[i + 1]
            i += 2
        else:
            i += 1
    if not (1 <= percent <= 100):
        print("错误: --percent 必须是1到100之间的整数")
        sys.exit(1)
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    data = load_data()
    tank = find_tank(data, tank_id)
    if tank is None:
        print(f"错误: 未找到ID为 {tank_id} 的鱼缸")
        sys.exit(1)
    record = {"date": date, "percent": percent, "additive": additive}
    tank["water_changes"].append(record)
    tank["water_changes"].sort(key=lambda r: r["date"])
    save_data(data)
    print(f"[{tank['name']}] 换水记录已添加:")
    print(f"  日期: {date} | 换水量: {percent}% | 添加剂: {additive or '无'}")


def cmd_dose(args):
    tank_id = int(args[0])
    date = None
    medicine = ""
    amount = 0
    unit = ""
    i = 1
    while i < len(args):
        if args[i] == "--date" and i + 1 < len(args):
            date = args[i + 1]
            i += 2
        elif args[i] == "--medicine" and i + 1 < len(args):
            medicine = args[i + 1]
            i += 2
        elif args[i] == "--amount" and i + 1 < len(args):
            amount = float(args[i + 1])
            i += 2
        elif args[i] == "--unit" and i + 1 < len(args):
            unit = args[i + 1]
            i += 2
        else:
            i += 1
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    data = load_data()
    tank = find_tank(data, tank_id)
    if tank is None:
        print(f"错误: 未找到ID为 {tank_id} 的鱼缸")
        sys.exit(1)
    record = {"date": date, "medicine": medicine, "amount": amount, "unit": unit}
    tank["doses"].append(record)
    tank["doses"].sort(key=lambda r: r["date"])
    save_data(data)
    print(f"[{tank['name']}] 加药记录已添加:")
    print(f"  日期: {date} | 药品: {medicine} | 用量: {amount}{unit}")


def cmd_monthly_cost(args):
    month = None
    rate = 0.0
    i = 0
    while i < len(args):
        if args[i] == "--month" and i + 1 < len(args):
            month = args[i + 1]
            i += 2
        elif args[i] == "--rate" and i + 1 < len(args):
            rate = float(args[i + 1])
            i += 2
        else:
            i += 1
    if month is None:
        month = datetime.now().strftime("%Y-%m")
    data = load_data()
    year, m = month.split("-")
    _, days_in_month = calendar.monthrange(int(year), int(m))
    total_kwh = 0.0
    print(f"{'='*50}")
    print(f" {month} 月度电费报告 (电价: {rate} 元/kWh, {days_in_month}天)")
    print(f"{'='*50}")
    for tank in data["tanks"]:
        kwh = tank["watts"] * 24 * days_in_month / 1000
        cost = kwh * rate
        total_kwh += kwh
        print(f"  [{tank['id']}] {tank['name']}: {tank['watts']}W × 24h × {days_in_month}d = {kwh:.1f} kWh → {cost:.2f} 元")
    total_cost = total_kwh * rate
    print(f"{'-'*50}")
    print(f"  合计: {total_kwh:.1f} kWh → {total_cost:.2f} 元")
    print(f"{'='*50}")


def cmd_remind(args):
    data = load_data()
    today = datetime.now()
    threshold = 7
    alerts = []
    for tank in data["tanks"]:
        if not tank["water_changes"]:
            alerts.append((tank, None))
        else:
            last_date_str = tank["water_changes"][-1]["date"]
            last_date = datetime.strptime(last_date_str, "%Y-%m-%d")
            delta = (today - last_date).days
            if delta > threshold:
                alerts.append((tank, delta))
    if not alerts:
        print("所有鱼缸换水都在7天以内，状态良好！")
        return
    print(f"{'='*50}")
    print(f" 换水提醒 (超过{threshold}天未换水)")
    print(f"{'='*50}")
    for tank, days in alerts:
        if days is None:
            print(f"  [{tank['id']}] {tank['name']}: 从未换水！")
        else:
            print(f"  [{tank['id']}] {tank['name']}: 已 {days} 天未换水")
    print(f"{'='*50}")


def main():
    if len(sys.argv) < 2:
        print("用法: python fishtank.py <命令> [参数]")
        print("命令:")
        print("  add '缸名' --liters N --watts N         添加鱼缸")
        print("  water-change ID --date D --percent N     换水记录")
        print("  dose ID --date D --medicine M --amount N 加药记录")
        print("  monthly-cost --month YYYY-MM --rate R    月度电费")
        print("  remind                                    换水提醒")
        sys.exit(0)
    command = sys.argv[1]
    rest = sys.argv[2:]
    if command == "add":
        cmd_add(rest)
    elif command == "water-change":
        cmd_water_change(rest)
    elif command == "dose":
        cmd_dose(rest)
    elif command == "monthly-cost":
        cmd_monthly_cost(rest)
    elif command == "remind":
        cmd_remind(rest)
    else:
        print(f"未知命令: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
