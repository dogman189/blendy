module.exports = async (kernel) => {
  const availablePort = await kernel.port()
  return {
    daemon: true,
    run: [
      {
        method: "shell.run",
        params: {
          venv: "env",
          path: "app/agent",
          env: {
            BLENDY_PORT: availablePort,
          },
          message: [
            "python main.py",
          ],
          on: [{
            "event": "/http:\\/\\/\\S+/",
            "done": true
          }]
        }
      },
      {
        method: "local.set",
        params: {
          url: "http://127.0.0.1:" + availablePort
        }
      }
    ]
  }
}
