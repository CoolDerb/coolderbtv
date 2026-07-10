# 📺 CoolDerbTV

## The Ultimate Free-TV Companion for Channels DVR

**Genesis v0.9.0-dev**

CoolDerbTV builds, filters, categorizes, deduplicates, splits, validates, and serves M3U playlists for Channels DVR.

## Features

- Multi-source M3U imports
- Filtering and category classification
- Duplicate grouping and stream scoring
- Automatic 500-channel playlist splitting
- JSON and HTML reports
- `build`, `doctor`, `dashboard`, and `version` commands
- Raspberry Pi installer

## Install

```bash
cd ~/channels-data
unzip CoolDerbTV_Genesis_v0.9.0-dev.zip
cd CoolDerbTV_Genesis_v0.9.0-dev
./install.sh
```

Then run:

```bash
coolderbtv build
coolderbtv doctor
coolderbtv dashboard
```

Add each generated `CoolDerb_Master_PartN.m3u` file as a separate Custom Channels source.
