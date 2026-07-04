module.exports = {
  version: "7.0",
  title: "Blendy",
  description: "AI-powered Blender VSE editing agent — edit video with natural language, powered by Ollama",
  icon: "icon.png",
  menu: async (kernel, info) => {
    let blenderExists = info.exists("app/blender/blender")
    let installing = info.running("install.js")
    let running = info.running("start.js")
    let updating = info.running("update.js")
    let resetting = info.running("reset.js")
    let ollamaInstalled = info.exists("/usr/local/bin/ollama") || info.exists("/usr/bin/ollama")

    if (installing) {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Installing",
        href: "install.js"
      }]
    } else if (blenderExists) {
      if (!ollamaInstalled) {
        return [{
          icon: "fa-solid fa-triangle-exclamation",
          text: "Ollama not found — install it first",
          href: "https://ollama.com/download"
        }, {
          default: true,
          icon: "fa-solid fa-power-off",
          text: "Start",
          href: "start.js"
        }, {
          icon: "fa-solid fa-arrows-rotate",
          text: "Update",
          href: "update.js"
        }, {
          icon: "fa-regular fa-circle-xmark",
          text: "Reset",
          href: "reset.js"
        }]
      }
      if (running) {
        let local = info.local("start.js")
        if (local && local.url) {
          return [{
            default: true,
            icon: "fa-solid fa-rocket",
            text: "Open Web UI",
            href: local.url
          }, {
            icon: "fa-solid fa-terminal",
            text: "Terminal",
            href: "start.js"
          }]
        } else {
          return [{
            default: true,
            icon: "fa-solid fa-terminal",
            text: "Terminal",
            href: "start.js"
          }]
        }
      } else if (updating) {
        return [{
          default: true,
          icon: "fa-solid fa-arrows-rotate",
          text: "Updating...",
          href: "update.js"
        }]
      } else if (resetting) {
        return [{
          default: true,
          icon: "fa-solid fa-broom",
          text: "Resetting...",
          href: "reset.js"
        }]
      } else {
        return [{
          default: true,
          icon: "fa-solid fa-power-off",
          text: "Start",
          href: "start.js"
        }, {
          icon: "fa-solid fa-arrows-rotate",
          text: "Update",
          href: "update.js"
        }, {
          icon: "fa-solid fa-plug",
          text: "Install",
          href: "install.js"
        }, {
          icon: "fa-regular fa-circle-xmark",
          text: "Reset",
          href: "reset.js"
        }]
      }
    } else {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Install",
        href: "install.js"
      }]
    }
  }
}
