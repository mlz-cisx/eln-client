# ELN Python client

Synchronous client for Python applications to interact with ELN.

## Installation

Requires Python 3.10 or newer. Installation also resolves `httpx` dependency.

```bash
python -m pip install "git+https://github.com/mlz-cisx/eln-client.git"
```

## Use

Create an API token in your ELN installation and supply the URL without `/api`.:

```bash
export ELN_URL="http://localhost:8000"
export ELN_TOKEN="your-api-token"
```

```python
import os

from eln_client import ELNClient

with ELNClient(
    base_url=os.environ["ELN_URL"],
    token=os.environ["ELN_TOKEN"],
) as eln:

    # list labbooks
    for labbook in eln.list_labbooks(limit=50, offset=0):
        print(labbook["pk"])
        entries = eln.list_entries(labbook["pk"])
        print(entries)

    # append new entries to an existing labbook:
    labbook_id = "00000000-0000-0000-0000-000000000001"  # use your labbook UUID
    note = eln.add_note(labbook_id, subject="Observation", content="Sample prepared.")
    picture = eln.add_picture(labbook_id, "plot.png", title="Measurement plot")
    attachment = eln.add_file(
        labbook_id, "results.csv", title="Results", description="Raw measurements"
    )
```


