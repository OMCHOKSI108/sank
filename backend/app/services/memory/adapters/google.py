"""Small concurrent snapshots of the user's approved Google services."""
import asyncio
import re
from urllib.parse import quote

import httpx

from app.services.memory.schemas import MemoryChunkDTO

DRIVE = "https://www.googleapis.com/drive/v3/files"
GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
TASKS = "https://tasks.googleapis.com/tasks/v1"
CHAT = "https://chat.googleapis.com/v1"
EXPORTS = {"document": "text/plain", "spreadsheet": "text/csv", "presentation": "text/plain"}


class GoogleReader:
    def __init__(self, client, provider, query, limit):
        self.client, self.provider, self.query, self.limit = client, provider, query, limit

    async def read(self, app):
        async with asyncio.timeout(6):
            return await getattr(self, app)()

    async def get(self, url, **params):
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    def item(self, app, key, *parts):
        text = " · ".join(str(v) for v in parts if v)
        return MemoryChunkDTO(source_provider=self.provider, external_item_id=f"{app}:{key}".replace("/", ":"),
                              external_container_id=app, content=f"{app}: {text[:5000]}", metadata_json={"app": app})

    def match(self, rows):
        if not self.query:
            return rows
        words = set(re.findall(r"\w+", self.query.casefold()))
        return [r for r in rows if words.intersection(re.findall(r"\w+", r.content.casefold()))]

    async def batch(self, jobs):
        results = await asyncio.gather(*jobs, return_exceptions=True)
        good = [x for x in results if isinstance(x, list)]
        if results and not good:
            raise ValueError("No Google detail requests succeeded")
        return [item for rows in good for item in rows][:self.limit]

    async def gmail(self):
        data = await self.get(GMAIL, q=self.query, maxResults=min(8, self.limit))

        async def message(key):
            msg = await self.get(f"{GMAIL}/{quote(key, safe='')}", format="metadata",
                                 metadataHeaders=["From", "Subject", "Date"])
            headers = [h["value"] for h in msg.get("payload", {}).get("headers", [])]
            return [self.item("Gmail", key, *headers, msg.get("snippet"))]

        return await self.batch([message(m["id"]) for m in data.get("messages", [])])

    async def drive(self):
        term = self.query.replace("\\", "\\\\").replace("'", "\\'")
        query = "trashed = false" + (f" and fullText contains '{term}'" if term else "")
        data = await self.get(DRIVE, q=query, pageSize=self.limit, orderBy="modifiedTime desc",
                              fields="files(id,name,mimeType,description,webViewLink)", supportsAllDrives="true",
                              includeItemsFromAllDrives="true")

        async def file(f, index):
            key = quote(f["id"], safe="")
            kind = f.get("mimeType", "").rsplit(".", 1)[-1]
            body = ""
            try:
                if index < 6 and kind in EXPORTS:
                    async with self.client.stream("GET", f"{DRIVE}/{key}/export", params={"mimeType": EXPORTS[kind]}) as res:
                        res.raise_for_status()
                        async for piece in res.aiter_text():
                            body += piece
                            if len(body) >= 5000:
                                break
                if index < 6 and kind == "form":
                    form = await self.get(f"https://forms.googleapis.com/v1/forms/{key}")
                    body = " ".join(i.get("title", "") for i in form.get("items", []))
            except httpx.HTTPError:
                pass  # Metadata remains useful for non-exportable files.
            return [self.item("Drive", f["id"], kind, f["name"], f.get("description"), f.get("webViewLink"), body)]

        return await self.batch([file(f, i) for i, f in enumerate(data.get("files", []))])

    async def calendar(self):
        data = await self.get("https://www.googleapis.com/calendar/v3/calendars/primary/events",
                              q=self.query, maxResults=self.limit, singleEvents="true", orderBy="updated")
        return [self.item("Calendar", e["id"], e.get("summary"), e.get("start"), e.get("location"),
                          e.get("description"), e.get("hangoutLink")) for e in data.get("items", [])
                if e.get("status") != "cancelled"]

    async def contacts(self):
        data = await self.get("https://people.googleapis.com/v1/people/me/connections",
                              personFields="names,emailAddresses", pageSize=self.limit)
        return self.match([self.item("Contacts", p["resourceName"], *[n.get("displayName") for n in p.get("names", [])],
                                     *[e["value"] for e in p.get("emailAddresses", [])])
                           for p in data.get("connections", [])])

    async def tasks(self):
        data = await self.get(f"{TASKS}/users/@me/lists", maxResults=4)

        async def tasks(group):
            rows = await self.get(f"{TASKS}/lists/{quote(group['id'], safe='')}/tasks", maxResults=self.limit)
            return self.match([self.item("Tasks", group["id"] + ":" + t["id"], group.get("title"), t.get("title"),
                                         t.get("notes"), t.get("due"), t.get("status")) for t in rows.get("items", [])])

        return await self.batch([tasks(g) for g in data.get("items", [])])

    async def chat(self):
        data = await self.get(f"{CHAT}/spaces", pageSize=5)

        async def messages(space):
            rows = await self.get(f"{CHAT}/{space['name']}/messages", pageSize=self.limit, orderBy="createTime DESC")
            return self.match([self.item("Chat", m["name"], space.get("displayName"), m.get("createTime"), m["text"])
                               for m in rows.get("messages", []) if m.get("text")])

        return await self.batch([messages(s) for s in data.get("spaces", [])])

    async def meet(self):
        data = await self.get("https://meet.googleapis.com/v2/conferenceRecords", pageSize=self.limit)
        return self.match([self.item("Meet", m["name"], m.get("space"), m.get("startTime"), m.get("endTime"))
                           for m in data.get("conferenceRecords", [])])

    async def classroom(self):
        data = await self.get("https://classroom.googleapis.com/v1/courses", pageSize=self.limit)
        return self.match([self.item("Classroom", c["id"], c.get("name"), c.get("section"), c.get("description"))
                           for c in data.get("courses", [])])
