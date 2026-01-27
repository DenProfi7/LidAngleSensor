# Lid Angle Sensor

Hi, I’m Sam Gold. Did you know that you have ~rights~ a lid angle sensor in your MacBook? [The ~Constitution~ human interface device utility says you do.](https://youtu.be/wqnHtGgVAUE?t=21)

This is a little utility that shows the angle from the sensor and, optionally, plays a wooden door creaking sound if you adjust it reeaaaaaal slowly.

## FAQ

**What is a lid angle sensor?**

Despite what the name would have you believe, it is a sensor that detects the angle of the lid.

**Which devices have a lid angle sensor?**

It was introduced with the 2019 16-inch MacBook Pro. If your laptop is newer, you probably have it. [People have reported](https://github.com/samhenrigold/LidAngleSensor/issues/13) that it **does not work on M1 devices**, I have not yet figured out a fix.

**My laptop should have it, why doesn't it show up?**

I've only tested this on my M4 MacBook Pro and have hard-coded it to look for a specific sensor. If that doesn't work, try running [this script](https://gist.github.com/samhenrigold/42b5a92d1ee8aaf2b840be34bff28591) and report the output in [an issue](https://github.com/samhenrigold/LidAngleSensor/issues/new/choose).

Known problematic models:

- M1 MacBook Air
- M1 MacBook Pro

**Can I use this on my iMac?**

Not yet tested. Feel free to slam your computer into your desk and make a PR with your results.

**Why?**

A lot of free time. I'm open to full-time work in NYC or remote. I'm a designer/design-engineer. https://samhenri.gold

**No I mean like why does my laptop need to know the exact angle of its lid?**

Oh. I don't know.

**Can I contribute?**

I guess.

**Why does it say it's by Lisa?**

I signed up for my developer account when I was a kid, used my mom's name, and now it's stuck that way forever and I can't change it. That's life.

**How come the audio feels kind of...weird?**

I'm bad at audio.

**Where did the sound effect come from?**

LEGO Batman 3: Beyond Gotham. But you knew that already.

**Can I turn off the sound?**

Yes, never click "Start Audio". But this energy isn't encouraged.

## Installation

**📖 Detailed Installation Guides:**
- [INSTALL.md](INSTALL.md) - Complete installation guide (English)
- [INSTALL_RU.md](INSTALL_RU.md) - Полное руководство по установке (Russian)

### Option 1: Download Pre-built App (Easiest)
1. Go to the [Releases](https://github.com/DenProfi7/LidAngleSensor/releases) page
2. Download the latest `LidAngleSensor.app.zip`
3. Unzip the file
4. Move `LidAngleSensor.app` to your Applications folder
5. Right-click the app and select "Open" (required for first launch due to macOS security)

### Option 2: Build from Source
**Requirements:**
- macOS
- Xcode (tested with Xcode 26, but should work with recent versions)

**Steps:**
1. Clone the repository:
   ```bash
   git clone https://github.com/DenProfi7/LidAngleSensor.git
   cd LidAngleSensor
   ```

2. Open the project in Xcode:
   ```bash
   open LidAngleSensor.xcodeproj
   ```

3. Build and run the project:
   - Press `⌘R` or click the "Play" button in Xcode
   - Or use the command line:
   ```bash
   xcodebuild -project LidAngleSensor.xcodeproj -scheme LidAngleSensor -configuration Release build
   ```

4. The built app will be in:
   ```
   ~/Library/Developer/Xcode/DerivedData/LidAngleSensor-*/Build/Products/Release/LidAngleSensor.app
   ```

5. Copy it to your Applications folder

### Option 3: Quick Install Script
For convenience, use the provided installation script:
```bash
chmod +x install.sh  # Make script executable (first time only)
./install.sh
```

Or run without making it executable:
```bash
bash install.sh
```

This will build the app and copy it to your Applications folder.

## Building

According to [this issue](https://github.com/samhenrigold/LidAngleSensor/issues/12), building requires having Xcode installed. I've only tested this on Xcode 26. YMMV.

## Related projects

- [Python library that taps into this sensor](https://github.com/tcsenpai/pybooklid)
