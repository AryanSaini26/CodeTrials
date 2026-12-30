window.sessionCapture = {
  "current": {
    "tool": {
      "name": "lookup",
      "description": "",
      "inputSchema": {
        "properties": {},
        "title": "lookupArguments",
        "type": "object"
      },
      "outputSchema": {
        "properties": {
          "result": {
            "title": "Result",
            "type": "integer"
          }
        },
        "required": [
          "result"
        ],
        "title": "lookupOutput",
        "type": "object"
      }
    },
    "reply": {
      "content": [
        {
          "type": "text",
          "text": "16"
        }
      ],
      "structuredContent": {
        "result": 16
      },
      "isError": false
    }
  },
  "bridge": {
    "tool": {
      "name": "lookup",
      "description": "",
      "inputSchema": {
        "properties": {},
        "title": "lookupArguments",
        "type": "object"
      }
    },
    "reply": {
      "content": [
        {
          "type": "text",
          "text": "16"
        }
      ],
      "structuredContent": {
        "result": 16
      },
      "isError": false
    }
  },
  "rollback": {
    "tool": {
      "name": "lookup",
      "description": "",
      "inputSchema": {
        "properties": {},
        "title": "lookupArguments",
        "type": "object"
      }
    },
    "reply": {
      "content": [
        {
          "type": "text",
          "text": "16"
        }
      ],
      "isError": false
    }
  }
};
