export const records = {
  "lost": {
    "status": "failed",
    "routes": [
      {
        "route": "old-old",
        "status": "passed",
        "stage": "restore",
        "rules": []
      },
      {
        "route": "new-new",
        "status": "passed",
        "stage": "restore",
        "rules": []
      },
      {
        "route": "old-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new-old",
        "status": "passed",
        "stage": "restore",
        "rules": []
      },
      {
        "route": "new-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old-new",
        "status": "changed",
        "stage": "restore",
        "rules": [
          "priority"
        ]
      }
    ]
  },
  "kept": {
    "status": "passed",
    "routes": [
      {
        "route": "old-old",
        "status": "passed",
        "stage": "restore",
        "rules": []
      },
      {
        "route": "new-new",
        "status": "passed",
        "stage": "restore",
        "rules": []
      },
      {
        "route": "old-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new-old",
        "status": "passed",
        "stage": "restore",
        "rules": []
      },
      {
        "route": "new-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old-new",
        "status": "passed",
        "stage": "restore",
        "rules": []
      }
    ]
  },
  "extra": {
    "status": "failed",
    "routes": [
      {
        "route": "old-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new-old",
        "status": "excluded",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old",
        "status": "rejected",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old-new",
        "status": "excluded",
        "stage": "read",
        "rules": []
      }
    ]
  },
  "strict": {
    "status": "passed",
    "routes": [
      {
        "route": "old-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new-old",
        "status": "excluded",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old-new",
        "status": "excluded",
        "stage": "read",
        "rules": []
      }
    ]
  },
  "dropped": {
    "status": "inconclusive",
    "routes": [
      {
        "route": "old-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-new",
        "status": "changed",
        "stage": "read",
        "rules": [
          "acknowledgements",
          "team"
        ]
      }
    ]
  },
  "routed": {
    "status": "passed",
    "routes": [
      {
        "route": "old-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "old-new-old",
        "status": "excluded",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old",
        "status": "passed",
        "stage": "read",
        "rules": []
      },
      {
        "route": "new-old-new",
        "status": "excluded",
        "stage": "read",
        "rules": []
      }
    ]
  },
  "sdk": {
    "status": "passed",
    "routes": [
      {
        "route": "old-old",
        "rules": [],
        "stage": "restore",
        "status": "passed"
      },
      {
        "route": "new-new",
        "rules": [],
        "stage": "restore",
        "status": "passed"
      },
      {
        "route": "old-new",
        "rules": [],
        "stage": "read",
        "status": "passed"
      },
      {
        "route": "old-new-old",
        "rules": [],
        "stage": "restore",
        "status": "passed"
      },
      {
        "route": "new-old",
        "rules": [],
        "stage": "read",
        "status": "passed"
      },
      {
        "route": "new-old-new",
        "rules": [],
        "stage": "restore",
        "status": "passed"
      }
    ]
  }
};
