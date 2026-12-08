import array
import math
import sys

# ITU-R BT.2111-3, Figure 1 and Tables 1, 2 and 5 (4K, HLG narrow).
# RGB entries below are nonlinear narrow-range 10-bit component codes.
def ycc(rgb):
    r, g, b = rgb
    y = 0.2627*r + 0.6780*g + 0.0593*b
    return tuple(math.floor(v + 0.5) for v in
                 (y, 512 + (b-y)*896/(876*2*(1-0.0593)),
                     512 + (r-y)*896/(876*2*(1-0.2627))))

def gray(v):
    return (v, v, v)

def colors(v):
    k = 64
    return [(v,v,v),(v,v,k),(k,v,v),(k,v,k),(v,k,v),(v,k,k),(k,k,v)]

widths = [412,412,412,408,412,412,412]
def upper(v):
    return [(480, gray(414)), *zip(widths, colors(v)), (480, gray(414))]

steps = [64,152,239,327,414,502,590,677,765,852,940,1019]
step_band = [(480, gray(721)), (412, gray(4))]
step_band += [(w//2, gray(code)) for w, pair in zip(widths[1:], zip(steps[::2], steps[1::2]))
              for code in pair]
step_band += [(480, gray(721))]
ramp = [(480,gray(64)), (1118,gray(4))]
ramp += [(2,gray(v)) for v in range(5,1019)]
ramp += [(214,gray(1019))]
bottom = [(160,(713,719,316)),(160,(538,709,718)),(160,(512,706,296)),
          (272,gray(64)),(140,gray(48)),(136,gray(64)),(140,gray(80)),
          (136,gray(64)),(140,gray(99)),(476,gray(64)),(876,gray(721)),
          (564,gray(64)),(160,(651,286,705)),(160,(639,269,164)),(160,(227,147,702))]
bands = [(180, upper(940)), (1080, upper(721)), (180, step_band),
         (180, ramp), (540, bottom)]
with open(sys.argv[1], "wb") as out:
    rate = sys.argv[2].split("/")
    out.write(f"YUV4MPEG2 W3840 H2160 F{rate[0]}:{rate[-1] if len(rate)>1 else 1} Ip A1:1 C420p10\nFRAME\n".encode())
    payload = out.tell()
    for plane in range(3):
        divisor = 2 if plane else 1
        for height, band in bands:
            assert sum(w for w,_ in band) == 3840
            row = array.array("H")
            for width, rgb in band:
                row.extend([ycc(rgb)[plane]] * (width//divisor))
            if sys.byteorder != "little":
                row.byteswap()
            out.write(row.tobytes() * (height//divisor))
    if sys.argv[3] == "live":
        # Write neutral crop marks directly into the 10-bit live background.
        patches = [(1868,0,104,24,64),(1880,0,80,12,721),
                   (1868,2136,104,24,64),(1880,2148,80,12,721),
                   (0,1028,24,104,64),(0,1040,12,80,721),
                   (3816,1028,24,104,64),(3828,1040,12,80,721)]
        for x,y,w,h,level in patches:
            for start,stride,div,code in ((0,3840,1,level),(3840*2160,1920,2,512),
                                          (3840*2160+1920*1080,1920,2,512)):
                line = code.to_bytes(2,"little") * (w//div)
                for line_y in range(y//div,(y+h)//div):
                    out.seek(payload+2*(start+line_y*stride+x//div))
                    out.write(line)
