#!__*__coding:utf-8__*__

import requests
import os
import sys
import json
import yaml

# obtain config from file
with open("config.yml", "r") as f:
    config = yaml.safe_load(f)

URL = config["environment"]["cloudUrl"] + "/frontoffice/api/system/v1/tickets"
API = "Bearer " + config["environment"]["apiKey"]
target_holder = config["user"]["target"]  # username, or leave black for all

# GET Ticket List
headers = {"Authorization": API}

if target_holder == "":
    if input("Deleting all tickets for all users on the server!  Are you sure? (y/n) ") != "y":
        exit()
    params = {"offset": 0, "limit": 100}
else:
    params = {"holder": target_holder, "offset": 0, "limit": 100}


response = requests.get(URL, headers=headers, params=params)
ticket_list = response.json()

try:
    ticket_list["tickets"]
except:
    print("Check config.yml file for correct API key and cloud URL")
    exit(1)

# Delete Tickets
for i in ticket_list["tickets"]:
    print(i)
    guid = i["guid"]
    print(guid)
    delete_rest_api = URL + "/" + guid
    response = requests.delete(delete_rest_api, headers=headers)
    print("Response:{}".format(response.status_code))
else:
    print("No more tickets with holder \"" + target_holder + "\". Done.")
