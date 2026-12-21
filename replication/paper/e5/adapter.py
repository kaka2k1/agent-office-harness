import json,sys
from orchestrator import cli_bench
from orchestrator.iot import LocalModel
base=LocalModel.call
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def call(self,route,**p):
    if route!='/api/chat' or not p.get('tools'):return base(self,route,**p)
    fs=[t.get('function',t) for t in p.pop('tools')]
    signatures={}
    for f in fs:
        schema=f.get('parameters',{})
        signatures[f['name']]={k+('' if k in schema.get('required',[]) else '?'):v.get('type','any') for k,v in schema.get('properties',{}).items()}
    rules="""Return exactly one JSON tool call per turn with keys name and arguments. The ? suffix marks optional fields, omit the suffix when calling. Use actual JSON booleans and arrays. Example: {"name":"record_plan","arguments":{"summary":"Fix behavior","steps":["Read","Edit","Check"]}}. Read a file before editing. Use edit_file with path, old_string and new_string to replace exact text. After editing use bash with command "python3 -m pytest -q". Use finish with summary and verification after checks. Respect all harness rules. Available signatures: """+js(signatures)
    history=[]
    for msg in p['messages']:
        role=msg['role']
        text=msg.get('content') or ''
        if msg.get('tool_calls'):text=js([x.get('function',x) for x in msg['tool_calls']])
        if role=='tool':role='user';text='Tool result '+msg.get('name','')+': '+text
        if role=='system':role='user'
        if history and role==history[-1]['role']:history[-1]['content']+='\n'+text
        else:history.append(dict(role=role,content=text))
    history[0]['content']+='\n'+rules
    if history[-1]['role']=='assistant':history.append(dict(role='user',content='Continue.'))
    history[-1]['content']+='\nNext JSON tool call (name, arguments):'
    p['messages']=history
    p.pop('think',None)
    p['format']={'type':'object','properties':{'name':{'type':'string','enum':list(signatures)},'arguments':{'type':'object'}},'required':['name','arguments'],'additionalProperties':False}
    raw=base(self,route,**p)
    try:
        obj=json.loads(raw['message']['content'])
        if obj['name'] in signatures and isinstance(obj['arguments'],dict):
            raw['message']={'role':'assistant','content':'','tool_calls':[{'function':obj}]}
    except (ValueError,KeyError,TypeError):pass
    return raw
LocalModel.call=call
if __name__=='__main__':cli_bench.main()
