"""華視界公開直播。"""
from urllib.parse import urljoin, urlsplit

from base.spider import Spider as BaseSpider


HOST = "https://huashijie.tv"
API = HOST + "/api.php/live/"
HLS = "application/x-mpegURL"
PAGE_SIZE = 200


class Spider(BaseSpider):
    def _json(self, endpoint, params=None):
        data = self.net.json(API + endpoint, {"params": params or {}, "timeout": 10000})
        if not isinstance(data, dict) or data.get("code") != 1 or not isinstance(data.get("list"), list):
            raise ValueError("華視界直播資料無法取得")
        return data

    def liveContent(self, url):
        groups = []
        for category in self._json("get_category")["list"]:
            if category.get("web_playable") != 1:
                continue
            channels = self._channels(category["cate_id"])
            if channels:
                name = category["cate_name"]
                groups.append({"name": "中國" if name == "中国/China" else name, "channel": channels})
        if not groups:
            raise ValueError("華視界目前沒有可用的公開直播")
        return groups

    def _channels(self, category):
        channels = []
        offset = 0
        while True:
            data = self._json("get_list", {
                "cate_id": category, "limit": PAGE_SIZE, "offset": offset, "orderby": "sort",
            })
            items = data["list"]
            total = data.get("total")
            if type(total) is not int or total < 0 or (not items and offset < total):
                raise ValueError("華視界直播分頁資料不完整")
            for item in items:
                if item.get("web_playable") != 1:
                    continue
                channel = self._channel(item)
                if channel:
                    channels.append(channel)
            offset += len(items)
            if offset >= total:
                return channels

    @staticmethod
    def _channel(item):
        urls = []
        seen = set()
        for line in item.get("live_url_list") or []:
            address = str(line.get("url") or "").strip()
            if address in seen:
                continue
            try:
                parsed = urlsplit(address)
            except ValueError:
                continue
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                continue
            seen.add(address)
            name = str(line.get("name") or "").replace("$", "＄").strip()
            urls.append(address + "$" + name if name else address)
        if not urls:
            return None
        logo = item.get("live_pic")
        return {
            "name": item["live_name"], "urls": urls, "format": HLS,
            "logo": urljoin(HOST + "/", logo) if logo else "",
            "header": {"Referer": f"{HOST}/index.php/live/play/id/{item['live_id']}.html"},
        }
