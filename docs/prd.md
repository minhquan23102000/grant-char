Help to build a CLI python tool that able to generate a follow data format into beautiful excel grant chart. 

Here the data format:

```
The .gantt file is simply a JSON document in a specific schema so that tools like onlinegantt.com can load and display it properly.

Here’s the required format (simplified schema):



{

"data": [

{

"TaskID": 1,

"TaskName": "Example Project",

"StartDate": "2025-09-01T00:00:00",

"EndDate": "2025-09-30T23:59:59",

"Predecessor": "",

"resources": [

{

"resourceId": "DevOps",

"resourceName": "DevOps"

}

],

"Progress": 0,

"color": "",

"subtasks": [

{

"TaskID": 2,

"TaskName": "Phase 1",

"StartDate": "2025-09-01T00:00:00",

"EndDate": "2025-09-10T23:59:59",

"Predecessor": "",

"resources": [],

"Progress": 50,

"color": "31",

"subtasks": []

},

{

"TaskID": 3,

"TaskName": "Phase 2",

"StartDate": "2025-09-11T00:00:00",

"EndDate": "2025-09-20T23:59:59",

"Predecessor": "2",

"resources": [],

"Progress": 0,

"color": "61",

"subtasks": []

}

]

}

],

"resources": [

{

"resourceId": "DevOps",

"resourceName": "DevOps"

}

],

"advanced": {

"workWeek": [

"Monday",

"Tuesday",

"Wednesday",

"Thursday",

"Friday",

"Saturday",

"Sunday"

]

}

}

Key rules:

TaskID: unique integer for each task (incrementing).

TaskName: string, the visible name of the task.

StartDate / EndDate: ISO datetime (YYYY-MM-DDTHH:mm:ss).

Predecessor: TaskID(s) that must finish before this task starts (string, e.g. "2,3").

resources: array of objects { "resourceId": "Name", "resourceName": "Name" }.

Progress: percent complete (0–100).

color: hue code ("" for default, or numbers like "31", "61", "91", etc.).

subtasks: recursive — same structure as parent tasks.

resources (root-level): a deduplicated list of all resources used.

advanced.workWeek: always include all 7 days.
```