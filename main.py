import requests
import pandas as pd
import json
import math

from argparse import ArgumentParser
from zoneinfo import ZoneInfo
from datetime import datetime

ET = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")

DATETIME_FORMATS = (
	"%H:%M %d/%m/%Y",
	"%I:%M%p %d/%m/%Y"
)

def is_nan(x):
	return isinstance(x, float) and math.isnan(x)

def convert_timezone_to_et(time_str: str, timezone: str):
	dt = None

	for format in DATETIME_FORMATS:
		try:
			dt = datetime.strptime(time_str, format)
			break
		except ValueError:
			pass

	if dt is None: raise ValueError

	dt = dt.replace(tzinfo=ZoneInfo(timezone))
	return dt.astimezone(UTC)

def convert_to_et_midnight(date_str: str):
	d = datetime.strptime(date_str, "%d/%m/%Y").date()
	return datetime(
		d.year, d.month, d.day, 0, 0, 0, tzinfo=UTC)

def pull_date_from_row(row: dict, metadata: dict, tz: str):
	all_day = row["time"] == "All Day"

	try:
		if all_day: raise
		time = row["time"] + " " + row["date"]
		new_time = convert_timezone_to_et(time, tz)
	except:
		if not all_day: metadata["time"] = row["time"]
		new_time = convert_to_et_midnight(row["date"])

	return new_time, all_day

def parse_row(row: dict, tz: str):
	metadata = {"detail": row["detail"]}

	new_time, all_day = pull_date_from_row(row, metadata, tz)

	impact = row["impact"]
	impact = impact[:1].upper() + impact[1:]
	if impact == "Gray": impact = "Grey"

	keys = ["actual", "forecast", "previous"]
	for key in keys:
		if is_nan(row[key]): continue
		metadata[key] = row[key]

	return {
		"date": new_time.isoformat(),
		"name": row["event"],
		"currencies": [row["currency"]],
		"metadata": metadata,
		"allDay": all_day,
		"folderColor": impact,
		"source": "forexfactory"
	}


def read_csv(csv_path: str, tz: str):
	df = pd.read_csv(
		csv_path,
		sep=",",
		header=0,
		encoding="utf-8")

	arr = df.to_dict(orient='records')
	body_arr = [parse_row(row, tz) for row in arr]

	return body_arr

def make_request(url: str, body):
	resp = requests.post(f"{url}/news/", json=body)
	# data = resp.json()

	if not resp.ok: print(resp.json()["message"])
	resp.raise_for_status()

def save_events(url: str, events):
	for event in events:
		make_request(url, event)


if __name__ == '__main__':
	parser = ArgumentParser(
		description="Turn fxfactory csv's into news events in the imerologio api")

	parser.add_argument('--server_url')
	parser.add_argument('--csv_path')
	parser.add_argument('--timezone')

	args = parser.parse_args()

	csv_path = args.csv_path
	server_url = args.server_url
	timezone = args.timezone if args.timezone else "Europe/Sofia"

	data = read_csv(csv_path, timezone)
	# print(json.dumps([d for d in data if d["date"] == "2024-11-01T00:00:00+00:00"], indent=2))
	# print(json.dumps([d for d in data if "time" in d["metadata"]], indent=2))

	save_events(server_url, data)