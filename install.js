module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: "mkdir -p app projects"
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "curl -#L https://download.blender.org/release/Blender4.2/blender-4.2.0-linux-x64.tar.xz -o blender.tar.xz",
          "tar -xf blender.tar.xz -C app/",
          "mv app/blender-* app/blender",
          "rm blender.tar.xz"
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
