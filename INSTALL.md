# Installation Guide for Lid Angle Sensor

This guide provides detailed instructions for installing the Lid Angle Sensor application on your macOS device.

## System Requirements

- **Operating System**: macOS (tested on M4 MacBook Pro)
- **Hardware**: MacBook with lid angle sensor (introduced with 2019 16-inch MacBook Pro)
- **Note**: M1 devices may have compatibility issues (see README.md for details)

## Installation Methods

### Method 1: Download Pre-built Application (Recommended for Most Users)

This is the easiest method if a pre-built release is available.

1. **Download the App**
   - Visit the [Releases page](https://github.com/DenProfi7/LidAngleSensor/releases)
   - Download the latest `LidAngleSensor.app.zip` file
   - The file will be downloaded to your Downloads folder

2. **Extract the Archive**
   - Double-click the downloaded `.zip` file
   - macOS will automatically extract it, creating `LidAngleSensor.app`

3. **Move to Applications**
   ```bash
   mv ~/Downloads/LidAngleSensor.app /Applications/
   ```
   Or simply drag and drop the app to your Applications folder in Finder

4. **First Launch**
   - **Important**: Due to macOS security (Gatekeeper), you must:
     - Navigate to Applications folder in Finder
     - Right-click (or Control-click) on `LidAngleSensor.app`
     - Select "Open" from the context menu
     - Click "Open" in the security dialog
   - After the first launch, you can open it normally

5. **Grant Permissions** (if prompted)
   - The app may request permissions to access system sensors
   - Click "OK" or "Allow" to grant necessary permissions

### Method 2: Build from Source Code

This method is for developers or users who want to build the latest version from source.

#### Prerequisites

1. **Install Xcode**
   - Download Xcode from the Mac App Store
   - Or download from [Apple Developer](https://developer.apple.com/xcode/)
   - Tested with Xcode 26, but recent versions should work

2. **Install Xcode Command Line Tools** (optional, for command-line building)
   ```bash
   xcode-select --install
   ```

#### Building Steps

1. **Clone the Repository**
   ```bash
   git clone https://github.com/DenProfi7/LidAngleSensor.git
   cd LidAngleSensor
   ```

2. **Open in Xcode**
   ```bash
   open LidAngleSensor.xcodeproj
   ```

3. **Configure Code Signing** (if building for yourself)
   - In Xcode, select the project in the navigator
   - Select the "LidAngleSensor" target
   - Go to "Signing & Capabilities" tab
   - Choose your development team or use "Sign to Run Locally"

4. **Build the Application**
   
   **Option A: Using Xcode GUI**
   - Select the scheme (usually "LidAngleSensor")
   - Choose your Mac as the destination
   - Press `⌘B` to build, or `⌘R` to build and run
   
   **Option B: Using Command Line**
   ```bash
   xcodebuild -project LidAngleSensor.xcodeproj \
              -scheme LidAngleSensor \
              -configuration Release \
              clean build
   ```

5. **Locate the Built Application**
   
   The app will be in:
   ```bash
   ~/Library/Developer/Xcode/DerivedData/LidAngleSensor-*/Build/Products/Release/LidAngleSensor.app
   ```
   
   To find it easily:
   ```bash
   find ~/Library/Developer/Xcode/DerivedData -name "LidAngleSensor.app" -path "*/Release/*"
   ```

6. **Install the Application**
   ```bash
   cp -R ~/Library/Developer/Xcode/DerivedData/LidAngleSensor-*/Build/Products/Release/LidAngleSensor.app /Applications/
   ```

### Method 3: Automated Installation Script

Use the provided installation script for a streamlined build and install process.

1. **Make the script executable** (first time only)
   ```bash
   chmod +x install.sh
   ```
   
   Or alternatively, run it directly with bash (no chmod needed):
   ```bash
   bash install.sh
   ```

2. **Run the installation script**
   ```bash
   ./install.sh
   ```

3. **Follow the prompts**
   - The script will:
     - Check for Xcode installation
     - Build the application
     - Ask for confirmation before removing any existing installation
     - Copy it to Applications folder (may request admin password)
     - Provide instructions for first launch

## Troubleshooting

### "Application is damaged and can't be opened"

This error occurs due to macOS Gatekeeper. Fix:
```bash
xattr -cr /Applications/LidAngleSensor.app
```

### App doesn't detect lid angle sensor

1. **Check compatibility**: Ensure your MacBook model has a lid angle sensor
2. **Run diagnostic script**: Use [this script](https://gist.github.com/samhenrigold/42b5a92d1ee8aaf2b840be34bff28591)
3. **Report issues**: If your device should be compatible, [open an issue](https://github.com/DenProfi7/LidAngleSensor/issues)

### Build errors in Xcode

1. **Clean build folder**: Product → Clean Build Folder (`⌘⇧K`)
2. **Update Xcode**: Ensure you have a recent version
3. **Check signing**: Verify code signing settings are correct

### Permission errors when copying to Applications

Use `sudo` if you have permission issues:
```bash
sudo cp -R [source-path] /Applications/
```

Or use Finder with administrator authentication.

## Uninstallation

To remove the application:

1. **Quit the application** if it's running
2. **Delete from Applications**
   ```bash
   rm -rf /Applications/LidAngleSensor.app
   ```
   Or drag it to Trash in Finder

3. **Remove preferences** (optional)
   ```bash
   rm -rf ~/Library/Preferences/com.LidAngleSensor.*
   rm -rf ~/Library/Application\ Support/LidAngleSensor
   ```

## Support

- **Issues**: [GitHub Issues](https://github.com/DenProfi7/LidAngleSensor/issues)
- **Original Project**: [samhenrigold/LidAngleSensor](https://github.com/samhenrigold/LidAngleSensor)

## Additional Resources

- [README.md](README.md) - Project overview and FAQ
- [LICENSE](LICENSE) - License information
