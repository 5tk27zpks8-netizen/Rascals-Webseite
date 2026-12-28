import sys; from PIL import Image
for f in sys.argv[1:]:
    a=Image.open(f).convert('RGB')
    if a.size[0]>2000: a.resize((a.size[0]//2,a.size[1]//2),Image.BOX).save(f)
