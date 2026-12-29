// Copy this file alone into ddsketch/ and run go test ./ddsketch -run '^TestWeightedRoundTrip$'.
package ddsketch

import (
	"fmt"
	"math"
	"testing"

	"github.com/DataDog/sketches-go/ddsketch/mapping"
	"github.com/DataDog/sketches-go/ddsketch/store"
)

type weightedResult struct {
	summary, stored float64
	plain           [4]float64 // Total, negative, zero and positive weights
	err             error
}

func weightedRoundTrip(t *testing.T, scale, zero float64) weightedResult {
	t.Helper()
	s, err := NewDefaultDDSketchWithExactSummaryStatistics(0.01)
	if err != nil {
		t.Fatal(err)
	}
	for _, point := range [][2]float64{{-3, 2}, {0, zero}, {7, 1}} {
		if err := s.AddWithCount(point[0], point[1]); err != nil {
			t.Fatal(err)
		}
	}
	m, err := mapping.NewLogarithmicMapping(0.02)
	if err != nil {
		t.Fatal(err)
	}
	n := s.ChangeMapping(m, store.DenseStoreConstructor, scale)
	result := weightedResult{summary: n.GetCount(), stored: n.DDSketch.GetCount()}
	var encoded []byte
	n.Encode(&encoded, false)
	d, err := DecodeDDSketch(encoded, store.DenseStoreConstructor, nil)
	if err != nil {
		result.err = err
		return result
	}
	result.plain = [4]float64{
		d.GetCount(), d.GetNegativeValueStore().TotalCount(),
		d.GetZeroCount(), d.GetPositiveValueStore().TotalCount(),
	}
	return result
}

func TestWeightedRoundTrip(t *testing.T) {
	for _, scale := range []float64{-2, 0, 1, 2} {
		for _, zero := range []float64{0.5, 1, math.Pi} {
			t.Run(fmt.Sprintf("scale=%g/zero=%g", scale, zero), func(t *testing.T) {
				total := 3 + zero
				want := [4]float64{total, 2, zero, 1}
				if scale < 0 {
					want[1], want[3] = want[3], want[1]
				}
				if scale == 0 {
					want = [4]float64{total, 0, total, 0}
				}
				check := func(name string, actual, expected float64) {
					if math.IsNaN(actual) || math.Abs(actual-expected) > 1e-12 {
						t.Errorf("%s = %g, want %g", name, actual, expected)
					}
				}
				got := weightedRoundTrip(t, scale, zero)
				check("exact summary", got.summary, total)
				check("stored weight", got.stored, total)
				if got.err != nil {
					t.Fatal(got.err)
				}
				for i, name := range []string{"plain total", "negative", "zero", "positive"} {
					check(name, got.plain[i], want[i])
				}
			})
		}
	}
}
