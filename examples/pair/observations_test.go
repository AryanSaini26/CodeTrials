// This companion emits measurements. The standalone test owns its assertions.
package ddsketch

import (
	"encoding/json"
	"fmt"
	"math"
	"testing"
)

func TestPairEvidence(t *testing.T) {
	for _, scale := range []float64{-2, 0, 1, 2} {
		for i, zero := range []float64{0.5, 1, math.Pi} {
			row := weightedRoundTrip(t, scale, zero)
			var plain any = row.plain
			if row.err != nil {
				plain = row.err.Error()
			}
			record, err := json.Marshal(map[string]any{
				"id":     fmt.Sprintf("scale%g-%s", scale, []string{"half", "one", "pi"}[i]),
				"inputs": map[string]float64{"scale": scale, "zero": zero},
				"steps": []map[string]any{
					{"operation": "summary", "value": row.summary},
					{"operation": "stored", "value": row.stored},
					{"operation": "plain", "value": plain},
				},
			})
			if err != nil {
				t.Fatal(err)
			}
			fmt.Printf("CODETRIALS %s\n", record)
		}
	}
}
