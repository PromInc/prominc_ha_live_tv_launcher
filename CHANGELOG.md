## 0.4.9
- Add a persistent XMLTV cache in Home Assistant storage, shared by integration entries using the same URL.
- Limit Open-EPG download attempts to once per 24 hours per URL, including across Home Assistant restarts.
- Reuse the last successful guide when a refresh fails or Open-EPG returns HTTP 429.
- Check the cache hourly without repeatedly downloading the guide.


