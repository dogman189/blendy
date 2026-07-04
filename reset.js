module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: [
          "rm -rf app/agent/env app/agent/__pycache__",
        ]
      }
    },
    {
      method: "notify",
      params: {
        html: "Blendy reset complete. Click 'Install' to reinstall."
      }
    }
  ]
}
