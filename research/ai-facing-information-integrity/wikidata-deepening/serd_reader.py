"""Read an inert Turtle byte string using system libserd; no imports/network resolution."""
import ctypes as C
lib=C.CDLL('libserd-0.so.0')
class Node(C.Structure):
 _fields_=[('buf',C.POINTER(C.c_uint8)),('n_bytes',C.c_size_t),('n_chars',C.c_size_t),('flags',C.c_uint32),('type',C.c_int)]
P=C.POINTER(Node); Base=C.CFUNCTYPE(C.c_int,C.c_void_p,P); Prefix=C.CFUNCTYPE(C.c_int,C.c_void_p,P,P); Statement=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,P,P,P,P,P,P); End=C.CFUNCTYPE(C.c_int,C.c_void_p,P)
lib.serd_reader_new.argtypes=[C.c_int,C.c_void_p,C.c_void_p,Base,Prefix,Statement,End];lib.serd_reader_new.restype=C.c_void_p
lib.serd_reader_read_string.argtypes=[C.c_void_p,C.c_char_p];lib.serd_reader_read_string.restype=C.c_int;lib.serd_reader_free.argtypes=[C.c_void_p];lib.serd_reader_free.restype=None

def parse_turtle(data):
 if not isinstance(data,bytes) or b'\x00' in data:raise ValueError('bad Turtle bytes')
 prefixes={};triples=[];errors=[]
 def node(n):
  if not n:return None
  v=n.contents; s=C.string_at(v.buf,v.n_bytes).decode('utf-8','strict')
  if v.type==3:
   p,l=s.split(':',1);s=prefixes[p]+l;return (2,s)
  return(v.type,s)
 @Base
 def base(_,n): return 0
 @Prefix
 def prefix(_,name,uri):
  try:prefixes[node(name)[1]]=node(uri)[1];return 0
  except Exception as e:errors.append(str(e));return 1
 @Statement
 def statement(_,flags,g,s,p,o,dt,lang):
  try:
   sv,pv,ov=node(s),node(p),node(o);triples.append((sv[1],pv[1],ov,node(dt),node(lang)));return 0
  except Exception as e:errors.append(str(e));return 1
 @End
 def end(_,n):return 0
 reader=lib.serd_reader_new(1,None,None,base,prefix,statement,end);assert reader
 try:status=lib.serd_reader_read_string(reader,data)
 finally:lib.serd_reader_free(reader)
 if status or errors:raise ValueError(f'Turtle parse error ({status}, {errors[:1]})')
 return triples

if __name__=='__main__':
 t=parse_turtle(b'@prefix ex: <http://example.invalid/> . ex:a ex:b "fixture"; ex:c ex:d .');assert t==[('http://example.invalid/a','http://example.invalid/b',(1,'fixture'),None,None),('http://example.invalid/a','http://example.invalid/c',(2,'http://example.invalid/d'),None,None)];print('PASS libserd Turtle parser smoke')
