from pathlib import Path
import pcbnew
D=Path(__file__).resolve().parent/'review'
lib=D/'Cart.pretty';lib.mkdir(exist_ok=True)
p=pcbnew.PCB_IO_KICAD_SEXPR()
b=pcbnew.LoadBoard(str(D/'cart.kicad_pcb'))
for fp in b.GetFootprints():
    p.FootprintSave(str(lib),fp)
print('local footprint definitions:',len(list(lib.glob('*.kicad_mod'))))
(D/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Cart")(type "KiCad")(uri "${KIPRJMOD}/Cart.pretty")(options "")(descr "1B embedded prototypes")))\n')
