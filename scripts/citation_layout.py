"""Shared bibliography heading rules for the Word and PDF tools."""

DEFAULT_BIBLIOGRAPHY_HEADING = "\u53c2\u8003\u6587\u732e"


def heading_key(value):
    return "".join(value.split()).rstrip("\uFF1A:").casefold()
