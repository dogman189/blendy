module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: "mkdir -p app projects app/agent"
      }
    },
    {
      when: "{{platform === 'linux'}}",
      method: "shell.run",
      params: {
        message: [
          "curl -#L https://download.blender.org/release/Blender4.2/blender-4.2.0-linux-x64.tar.xz -o blender.tar.xz",
          "test -f blender.tar.xz && echo 'Download OK' || { echo 'Download failed'; exit 1; }",
          "tar -xf blender.tar.xz -C app/",
          "mv app/blender-* app/blender",
          "rm blender.tar.xz"
        ]
      }
    },
    {
      when: "{{platform === 'darwin'}}",
      method: "shell.run",
      params: {
        message: [
          "curl -#L https://download.blender.org/release/Blender4.2/blender-4.2.0-macos-arm64.dmg -o blender.dmg",
          "test -f blender.dmg && echo 'Download OK' || { echo 'Download failed'; exit 1; }",
          "hdiutil attach blender.dmg",
          "cp -R /Volumes/Blender/Blender.app app/blender",
          "hdiutil detach /Volumes/Blender",
          "rm blender.dmg"
        ]
      }
    },
    {
      when: "{{platform === 'win32'}}",
      method: "shell.run",
      params: {
        message: [
          "curl -#L https://download.blender.org/release/Blender4.2/blender-4.2.0-windows-x64.zip -o blender.zip",
          "test -f blender.zip && echo 'Download OK' || { echo 'Download failed'; exit 1; }",
          "tar -xf blender.zip -C app/",
          "mv app/blender-* app/blender",
          "rm blender.zip"
        ]
      }
    },
    {
      method: "shell.run",
      params: {
        venv: "env",
        path: "app/agent",
        message: [
          "uv pip install -r requirements.txt"
        ]
      }
    },
    {
      method: "notify",
      params: {
        html: "Blendy installed! Click 'Start' to launch."
      }
    }
  ]
}
