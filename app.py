import hashlib, os, struct, time, uuid
import streamlit as st

MAGIC=b'JLEY'; VERSION=1; HEADER_SIZE=70
MUTATIONS=['Truncate','Bad magic','Bad payload length','Bad name length','Extreme dimensions','Bad integrity hash','Random mutation','Trailing data']

st.set_page_config(page_title='JLEY Forge', page_icon='⚒️', layout='wide')
st.markdown('''<style>.block-container{max-width:1100px;padding-top:2rem}.hero{padding:1.5rem;border:1px solid rgba(128,128,128,.25);border-radius:18px;margin-bottom:1rem}.card{padding:1rem;border:1px solid rgba(128,128,128,.22);border-radius:14px;margin:.7rem 0}.small{opacity:.7}</style>''', unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>⚒️ JLEY Forge</h1><p class="small">Controlled file laboratory · JLEY format v1</p></div>', unsafe_allow_html=True)

def payload_bytes(size):
    p=b'JLEY-FORGE-EXPERIMENTAL-DATA-SAFE-LOCAL-TESTING-'
    return (p*((size//len(p))+1))[:size]

def build_file(name,width,height,size):
    nb=name.encode(); payload=payload_bytes(size); fid=uuid.uuid4().bytes; ts=int(time.time()); digest=hashlib.sha256(payload).digest()
    header=MAGIC+struct.pack('>B',VERSION)+struct.pack('>B',len(nb))+struct.pack('>H',width)+struct.pack('>H',height)+struct.pack('>Q',ts)+struct.pack('>I',len(payload))+fid+digest
    return header+nb+payload

def mutate(data,kind):
    b=bytearray(data)
    if kind=='Truncate': return bytes(b[:max(1,len(b)//2)])
    if kind=='Bad magic': b[:4]=b'BAD!'
    elif kind=='Bad payload length': b[18:22]=struct.pack('>I',0xFFFFFFFF)
    elif kind=='Bad name length': b[5]=255
    elif kind=='Extreme dimensions': b[6:8]=struct.pack('>H',65535); b[8:10]=struct.pack('>H',65535)
    elif kind=='Bad integrity hash': b[38:70]=os.urandom(32)
    elif kind=='Random mutation':
        start=min(70,len(b))
        if start<len(b):
            for _ in range(min(25,len(b)-start)):
                p=start+int.from_bytes(os.urandom(4),'big')%(len(b)-start); b[p]^=os.urandom(1)[0]
    elif kind=='Trailing data': b+=b'JLEY-TRAILING-TEST-DATA'
    return bytes(b)

def inspect(data):
    if len(data)<HEADER_SIZE:return {'valid':False,'reason':'File is smaller than minimum header.'}
    try:
        magic=data[:4]; version=data[4]; n=data[5]; width=struct.unpack('>H',data[6:8])[0]; height=struct.unpack('>H',data[8:10])[0]; ts=struct.unpack('>Q',data[10:18])[0]; plen=struct.unpack('>I',data[18:22])[0]; fid=str(uuid.UUID(bytes=data[22:38])); expected=data[38:70]
        ns=70; ne=ns+n
        if ne>len(data): return {'valid':False,'reason':'Name extends beyond file.'}
        name=data[ns:ne].decode('utf-8','replace'); ps=ne; pe=ps+plen
        if pe>len(data): return {'valid':False,'reason':'Declared payload exceeds actual file.','magic':repr(magic),'version':version,'payload_length':plen,'name':name,'file_id':fid}
        actual=hashlib.sha256(data[ps:pe]).digest(); ok=magic==MAGIC and version==VERSION and actual==expected and pe==len(data)
        return {'valid':ok,'reason':'OK' if ok else 'Header, version, integrity, or trailing-data check failed.','magic':repr(magic),'version':version,'name':name,'width':width,'height':height,'timestamp':ts,'payload_length':plen,'file_id':fid,'hash_ok':actual==expected,'trailing_bytes':max(0,len(data)-pe)}
    except Exception as e:return {'valid':False,'reason':str(e)}

if 'files' not in st.session_state: st.session_state.files=[]

t1,t2,t3=st.tabs(['⚒️ Forge','🔎 Inspect','ℹ️ About'])
with t1:
    c1,c2,c3=st.columns(3)
    with c1: mb=st.number_input('Payload size (MB)',0.1,25.0,1.0,0.1)
    with c2: width=st.number_input('Width',1,65535,3840)
    with c3: height=st.number_input('Height',1,65535,2160)
    name=st.text_input('File label','JLEY-FORGE')
    mutation=st.selectbox('Mutation',['Normal']+MUTATIONS)
    if st.button('⚡ Forge file',use_container_width=True):
        data=build_file(name,width,height,int(mb*1024*1024))
        if mutation!='Normal': data=mutate(data,mutation)
        fn='jley_normal.jley' if mutation=='Normal' else 'jley_'+mutation.lower().replace(' ','_')+'.jley'
        st.session_state.files.insert(0,{'name':fn,'data':data,'mutation':mutation})
        st.success(f'Created {fn} · {len(data):,} bytes')
    st.divider(); st.subheader('Generated files')
    if not st.session_state.files: st.info('No files generated in this browser session.')
    for i,item in enumerate(st.session_state.files):
        with st.container(border=True):
            a,b,c=st.columns([3,2,1]); info=inspect(item['data'])
            with a: st.write(f"**{item['name']}**"); st.caption(f"{item['mutation']} · {len(item['data']):,} bytes")
            with b: st.write('Valid' if info.get('valid') else 'Malformed / invalid')
            with c: st.download_button('⬇️ Download',item['data'],item['name'],'application/octet-stream',key=f'dl{i}')
with t2:
    st.subheader('Inspect a JLEY file')
    up=st.file_uploader('Upload a .jley file',type=['jley'])
    if up:
        info=inspect(up.getvalue())
        st.write(f"**{up.name}** · {len(up.getvalue()):,} bytes")
        (st.success if info.get('valid') else st.error)(info.get('reason','Unknown'))
        st.json(info)
with t3:
    st.write('JLEY Forge generates and inspects deliberately malformed files in a custom JLEY format for controlled defensive testing. It does not generate exploit payloads for WhatsApp or other third-party software and does not send files to accounts.')
