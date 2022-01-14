#!__*__coding:utf-8__*__

import requests
import os
import sys
import json

### -------- CONFIG --------- ###
URL = "https://presalesapacstaging.quadientcloud.com.au/frontoffice/api/system/v1/tickets"
API = "Bearer 0xAzcavRXDIVd4LgguJsTgEXAm9lEPHEmykiK4vl8B61"
target_holder = "a.be@cee.de"  # username, or leave black for all
### ------------------------- ###

# GET Ticket List
headers = {"Authorization": API}

if target_holder == "":
    if input("Are you sure? (y/n) - typing 'y' will delete all tickets on the server!: ") != "y":
        exit()
    params = {"offset": 0, "limit": 100}
else:
    params = {"holder": target_holder, "offset": 0, "limit": 100}


response = requests.get(URL, headers=headers, params=params)
ticket_list = response.json()

# Delete Tickets
for i in ticket_list["tickets"]:
    print(i)
    guid = i["guid"]
    print(guid)
    delete_rest_api = URL + "/" + guid
    response = requests.delete(delete_rest_api, headers=headers)
    print("Response:{}".format(response.status_code))
