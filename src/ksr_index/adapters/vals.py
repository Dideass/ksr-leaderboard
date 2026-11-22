from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urlparse

from ..identity import public_model_identity
from .base import AdapterError, FetchResult, SourceAdapter


class _LeaderboardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_body = False
        self.in_row = False
        self.in_cell = False
        self.cells = []
        self.cell = []
        self.model_path = ""
        self.rows = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tbody":
            self.in_body = True
        elif self.in_body and tag == "tr":
            self.in_row, self.cells, self.model_path = True, [], ""
        elif self.in_row and tag in {"td", "th"}:
            self.in_cell, self.cell = True, []
        elif self.in_cell and tag == "a" and attrs.get("href", "").startswith("/models/"):
            self.model_path = attrs["href"]

    def handle_data(self, data):
        if self.in_cell:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.in_cell and tag in {"td", "th"}:
            self.cells.append("".join(self.cell).strip())
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.model_path and len(self.cells) >= 3:
                self.rows.append((self.model_path, self.cells))
            self.in_row = False
        elif tag == "tbody":
            self.in_body = False


class ValsLeaderboardAdapter(SourceAdapter):
    def parse(self, result: FetchResult):
        parser = _LeaderboardParser()
        parser.feed(result.content.decode("utf-8"))
        observations = []
        for path, cells in parser.rows:
            score_column = int(self.source.get("score_column", 2))
            if len(cells) <= score_column or not re.fullmatch(r"\d+", cells[0]) or not re.fullmatch(r"\d+(?:\.\d+)?%", cells[score_column]):
                continue
            source_name = cells[1]
            model_key = urlparse(path).path.rsplit("/", 1)[-1]
            provider, _, slug = model_key.partition("_")
            identity = public_model_identity(name=source_name, slug=slug, provider=provider,
                                             release_date=result.retrieved_at[:10])
            alias = self.aliases.resolve(self.source_id, source_name)
            if alias:
                identity.update({key: value for key, value in alias.items() if key in identity and value})
            observations.append(self._observation(
                source_model_name=source_name, benchmark_id=self.source["benchmark_id"],
                benchmark_version=self.source["benchmark_version"], raw_score=float(cells[score_column][:-1]),
                metric="pass_rate", retrieved_at=result.retrieved_at, raw_hash=result.sha256,
                identity=identity,
            ))
        return observations
