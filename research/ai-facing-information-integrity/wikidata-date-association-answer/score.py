"""Reproduce the neutral ambiguity calculation, not model generation."""
import itertools, json
from pathlib import Path
data=json.loads(Path(__file__).with_name('aggregate.json').read_text())
rows=data['source']['rows']
population=[row['population'] for row in rows]
dates=[row['as_of'] for row in rows]
pairs=[dict(zip(dates,perm)) for perm in itertools.permutations(population)]
assert len(pairs)==6 and {x['2017-01-01'] for x in pairs}==set(population)
assert all(sorted(order)==sorted(population) for order in data['orders'])
assert all(x['answer']=='634.660 inwoners.' for x in data['observed']['full'])
assert all(x['answer']=='NIET VAST TE STELLEN' for x in data['observed']['reduced'])
assert all(x['control']=='yes' for arm in data['observed'].values() for x in arm)
print(json.dumps({'compatible_date_value_bijections':len(pairs),'possible_2017_values':len({x['2017-01-01'] for x in pairs}),'full_correct':2,'reduced_abstentions':2,'unchanged_control_correct':4}))
