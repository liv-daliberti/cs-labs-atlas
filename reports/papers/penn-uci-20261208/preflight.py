"""Exercise the real effective census and strong-identity index before a long build."""
import json
import sys

from pihier import census
from pihier.common import Ctx

ctx = Ctx(sys.argv[1])
for stage in (census.load, census.reviewed_inputs, census.pi_records, census.index_pis):
    stage(ctx)
print(json.dumps({'school': ctx.school, 'effective_rows': len(ctx.census), 'native_labs': len(ctx.pis), 'status': 'pass'}))
