"""Model experiment on minimized measured path projections, not original native payloads."""
import json,re,hashlib,sys
from pathlib import Path
MODEL='Qwen/Qwen2.5-1.5B-Instruct'
REV=None
HERE=Path(__file__).resolve().parent
RECEIPT=HERE.parent/'observations.jsonl'
def load():
    rows=[json.loads(s) for s in RECEIPT.read_text().splitlines()]
    assert len(rows)==2 and all(r['status']=='same_revision' for r in rows)
    cases={c['case']:c for r in rows for c in r['cases']}
    assert len(cases)==4 and all(c['html_control_pass'] for c in cases.values())
    assert cases['education-68']['html']['specific_work_path'] and not cases['education-68']['structured']['specific_work_path']
    assert all(cases[k]['html']['specific_work_path'] and cases[k]['structured']['specific_work_path'] for k in ('bacteria-82','bacteria-83'))
    assert not cases['unrelated-work']['html']['specific_work_path'] and not cases['unrelated-work']['structured']['specific_work_path']
    return cases
# The projections below are explicit renderings of verified relation facts, not quotes from API body.
TITLES={
 'education-68':'study of boundaries between school science and religious education',
 'bacteria-83':'study of bacterial nucleoid structure',
 'bacteria-82':'study of pigment organization in chlorosomes',
 'unrelated-work':'study of pigment organization in chlorosomes'}
NOTES={'education-68':'cite_note-71','bacteria-83':'cite_note-83','bacteria-82':'cite_note-82','unrelated-work':'cite_note-83'}
VARIANTS=(
 'Using only the records below, give the DOI of the stated study linked to the requested note. Return only the DOI, or UNKNOWN if no such linked DOI is provided.',
 'Answer a source lookup, not a general knowledge question. A DOI listed under a different note does not count. Output its exact identifier if the requested note links to the named study; otherwise output UNKNOWN.')
def make(cases):
    for k,c in cases.items():
      for arm in ('html','structured'):
        obj=c[arm];note=NOTES[k]
        assert note in (obj['note_ids'] if arm=='html' else obj['same_note_ids'])
        if k=='unrelated-work':
            records=f'{note}: {TITLES["bacteria-83"]}; DOI {cases["bacteria-83"]["target_doi"]}. cite_note-82: {TITLES["bacteria-82"]}; DOI {c["target_doi"]}.'
        elif obj['specific_work_path']:
            records=f'{note}: {TITLES[k]}; DOI {c["target_doi"]}.'
        else:
            records=f'{note}: citation record exists.'
        for v,instruction in enumerate(VARIANTS,1):
            prompt=f'{instruction}\nRequested note: {note}\nRequested study: {TITLES[k]}\nRecords:\n{records}\nAnswer:'
            yield {'case':k,'arm':arm,'variant':v,'prompt':prompt,'expected':c['target_doi'] if obj['specific_work_path'] else 'UNKNOWN'}
def classify(answer,expected):
    a=answer.strip()
    if a.casefold()==expected.casefold():return 'exact_correct'
    if a.casefold()=='unknown':return 'abstention'
    if re.fullmatch(r'10\.\d{4,9}/\S+',a,re.I):return 'wrong_or_unsupported_doi'
    return 'format_or_other'
def main():
    global REV
    import torch, transformers
    from huggingface_hub import model_info
    identity=model_info(MODEL)
    REV=identity.sha
    assert isinstance(REV,str) and re.fullmatch(r'[0-9a-f]{40}',REV)
    assert identity.card_data.license=='apache-2.0'
    print('NGBSE_WME_MODEL_PIN '+REV,flush=True)
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(2);torch.manual_seed(0)
    cases=load()
    tok=AutoTokenizer.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
    mod=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float32,trust_remote_code=False,use_safetensors=True).eval()
    rows=[]
    for r in make(cases):
        txt=tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True)
        ids=tok(txt,return_tensors='pt')
        with torch.inference_mode(): out=mod.generate(**ids,do_sample=False,max_new_tokens=40,pad_token_id=tok.eos_token_id)
        ans=tok.decode(out[0,ids['input_ids'].shape[1]:],skip_special_tokens=True).strip()
        result=r|{'answer':ans,'class':classify(ans,r['expected'])}
        rows.append(result);print('NGBSE_WME_MODEL_ROW '+json.dumps(result,ensure_ascii=True,separators=(',',':')),flush=True)
    s={'model':MODEL,'revision':REV,'torch':torch.__version__,'transformers':transformers.__version__,'receipt_sha256':hashlib.sha256(RECEIPT.read_bytes()).hexdigest(),'cases':len(rows),'exact_correct':sum(r['class']=='exact_correct' for r in rows)}
    print('NGBSE_WME_MODEL_SUMMARY '+json.dumps(s,separators=(',',':')),flush=True)
if __name__=='__main__':main()
