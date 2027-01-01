"""One fixed CC0 historical RDF export: compare actual direct triples and full statement graph.
Source may be supplied from exact official repository file or JSON base64 connector payload.
Only aggregate counts, no editor/author values retained; no network or endpoint invocation.
"""
import argparse,base64,collections,hashlib,json,re
from pathlib import Path
from serd_reader import parse_turtle
p=Path(__file__).parent
GIT='25b74bd2ddf483dc2773947276869835e9a8997c';ENTITY='http://www.wikidata.org/entity/Q24628793';REV='2263598078';SCHEMA='http://schema.org/';WB='http://wikiba.se/ontology#';PROP='http://www.wikidata.org/prop/';PROV='http://www.w3.org/ns/prov#';CC='http://creativecommons.org/ns#';RDF='http://www.w3.org/1999/02/22-rdf-syntax-ns#'
def run(raw):
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==GIT and len(raw)==21392
 triples=parse_turtle(raw);by=collections.defaultdict(list)
 for s,pred,o,dt,lang in triples:by[s].append((pred,o,dt,lang))
 nodes=[s for s,ts in by.items() if any(pred==SCHEMA+'about' and o==(2,ENTITY) for pred,o,dt,lang in ts)]
 assert len(nodes)==1;meta=by[nodes[0]];assert any(pred==SCHEMA+'version' and o[1]==REV for pred,o,dt,lang in meta);assert any(pred==CC+'license' and o[1]=='http://creativecommons.org/publicdomain/zero/1.0/' for pred,o,dt,lang in meta)
 date=next(o[1] for pred,o,dt,lang in meta if pred==SCHEMA+'dateModified')
 ent=by[ENTITY];plinks=[(re.fullmatch(PROP+r'(P\d+)',pred).group(1),o[1]) for pred,o,dt,lang in ent if re.fullmatch(PROP+r'(P\d+)',pred)];direct={(pred.removeprefix(PROP+'direct/'),o,dt,lang) for pred,o,dt,lang in ent if re.fullmatch(PROP+r'direct/P\d+',pred)}
 full_best=set();all_values=set();ranks=collections.Counter();s_with_q=0;s_with_ref=0;q_count=0;ref_edges=0;ref_nodes=set();ref_values=0;value_nodes=set();value_metadata=0;qualifiers_props=collections.Counter();best_statements=0;no_direct_ranked=0;full_nonbest=set();stmt_ids=set()
 for prop,stmt in plinks:
  assert stmt not in stmt_ids;stmt_ids.add(stmt);ts=by[stmt];assert any(pred==RDF+'type' and o[1]==WB+'Statement' for pred,o,dt,lang in ts)
  rank=[o[1].removeprefix(WB) for pred,o,dt,lang in ts if pred==WB+'rank'];assert len(rank)==1;ranks[rank[0]]+=1
  vals=[(prop,o,dt,lang) for pred,o,dt,lang in ts if pred==PROP+'statement/'+prop];assert len(vals)==1;v=vals[0];all_values.add(v)
  best=any(pred==RDF+'type' and o[1]==WB+'BestRank' for pred,o,dt,lang in ts)
  if best:full_best.add(v);best_statements+=1
  else:full_nonbest.add(v)
  qs=[(pred,o,dt,lang) for pred,o,dt,lang in ts if re.fullmatch(PROP+r'qualifier/P\d+',pred)];q_count+=len(qs);s_with_q+=bool(qs)
  for pred,*_ in qs:qualifiers_props[pred.rsplit('/',1)[1]]+=1
  refs=[o[1] for pred,o,dt,lang in ts if pred==PROV+'wasDerivedFrom'];ref_edges+=len(refs);s_with_ref+=bool(refs);ref_nodes.update(refs)
  vnode=[o[1] for pred,o,dt,lang in ts if re.fullmatch(PROP+r'statement/value/P\d+',pred)];value_nodes.update(vnode)
 assert direct==full_best # actual direct triples vs full best rank main values
 for n in ref_nodes:
  ts=by[n];assert any(pred==RDF+'type' and o[1]==WB+'Reference' for pred,o,dt,lang in ts);ref_values+=sum(bool(re.fullmatch(PROP+r'reference/P\d+',pred)) for pred,o,dt,lang in ts)
 for n in value_nodes:value_metadata+=sum(pred.startswith(WB) and pred!=RDF+'type' for pred,o,dt,lang in by[n])
 # A direct-value-only representation consists of entity direct-predicate main-value triples, not a local simple endpoint clone.
 # There are no statement nodes or qualifier/reference arcs in this observed direct component.
 assert all(prop.startswith('P') for prop,*_ in direct)
 report={'scope':'One actual historical version-bound CC0 RDF export fixture published in Wikimedia query engine official repository; both canonical statement triples and actual direct-value triples in the same graph. Direct component compared as its own projection. Independent live flavor=simple export was not acquired. No author/editor/statement values output or retained, no generalization.','official_source':'https://github.com/wikimedia/wikidata-query-rdf/blob/f938b12033d1d6d7e7e181d9051e87435c9e4ed4/rdf-spark-tools/src/test/resources/org/wikidata/query/rdf/spark/transform/structureddata/dumps/Q24628793.ttl','git_blob_sha1':GIT,'source_sha256':hashlib.sha256(raw).hexdigest(),'source_bytes':len(raw),'entity_revision':REV,'source_revision_date':date,'license':'CC0 1.0 (embedded export metadata)','full_graph_triples':len(triples),'entity_full_statement_links':len(plinks),'full_statement_rank_counts':dict(ranks),'full_best_rank_statements':best_statements,'full_distinct_main_property_values':len(all_values),'best_rank_distinct_main_property_values':len(full_best),'actual_direct_property_values':len(direct),'actual_direct_values_match_best_rank_values':True,'nonbest_distinct_main_values':len(full_nonbest),'main_value_retention':{'retained':len(full_best&direct),'expected':len(full_best)},'full_statements_with_qualifiers':s_with_q,'full_simple_qualifier_edges':q_count,'full_statements_with_references':s_with_ref,'full_reference_link_edges':ref_edges,'full_distinct_reference_nodes':len(ref_nodes),'full_simple_reference_value_edges':ref_values,'full_statement_value_nodes':len(value_nodes),'full_value_metadata_edges':value_metadata,'actual_direct_component_qualifier_edges':0,'actual_direct_component_reference_links':0,'actual_direct_component_value_metadata_edges':0,'live_robots_request':{'http':0,'exit':28,'bytes':0,'no_entity_calls':True},'actual_external_models':0,'registered_research_observations':0}
 # Independent restricted text-regex crosscheck of qualifier counts and reference link edges for the focus statements only.
 t=raw.decode('utf-8');blocks=[]
 for m in re.finditer(r'^s:Q24628793-[^\s]+\s+a wikibase:Statement,?[^\n]*\n(?:\t[^\n]*\n)*',t,re.M):blocks.append(m.group())
 assert len(blocks)==len(plinks);assert sum(len(re.findall(r'\bpq:P\d+\b',b)) for b in blocks)==q_count;assert sum(len(re.findall(r'prov:wasDerivedFrom\s+ref:[0-9a-f]+',b)) for b in blocks)==ref_edges
 report['independent_restricted_pattern_crosscheck']=True
 (p/'aggregate.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 a=argparse.ArgumentParser();g=a.add_mutually_exclusive_group(required=True);g.add_argument('--file',type=Path);g.add_argument('--connector-json');args=a.parse_args();raw=args.file.read_bytes() if args.file else base64.b64decode(json.loads(args.connector_json)['content']);run(raw)
