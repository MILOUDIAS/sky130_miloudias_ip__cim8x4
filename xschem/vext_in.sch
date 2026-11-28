v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {VEXT pad-side HV switch, series resistor and clamps (vext_in)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=en}
C {devices/ipin.sym} -200 -40 0 0 {name=p2 lab=enb}
C {devices/iopin.sym} -200 0 0 0 {name=p3 lab=pad}
C {devices/iopin.sym} -200 40 0 0 {name=p4 lab=core}
C {devices/iopin.sym} -200 80 0 0 {name=p5 lab=vpa}
C {devices/iopin.sym} -200 120 0 0 {name=p6 lab=vp}
C {devices/iopin.sym} -200 160 0 0 {name=p7 lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 200 100 0 1 {name=Mpadn L=0.5 W=10 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 440 100 0 0 {name=Mpadp L=0.5 W=10 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 180 70 180 40 {}
N 180 40 460 40 {}
N 460 40 460 70 {}
N 180 130 180 160 {}
N 180 160 460 160 {}
N 460 160 460 130 {}
N 320 40 320 20 {}
C {devices/lab_pin.sym} 320 20 1 0 {name=l8 sig_type=std_logic lab=pad}
N 220 100 240 100 {}
C {devices/lab_pin.sym} 240 100 0 1 {name=l9 sig_type=std_logic lab=en}
N 420 100 400 100 {}
C {devices/lab_pin.sym} 400 100 0 0 {name=l10 sig_type=std_logic lab=enb}
N 180 100 120 100 {}
C {devices/lab_pin.sym} 120 100 0 0 {name=l11 sig_type=std_logic lab=vn}
N 460 100 520 100 {}
C {devices/lab_pin.sym} 520 100 0 1 {name=l12 sig_type=std_logic lab=vpa}
C {sky130_fd_pr/res_high_po_1p41.sym} 320 260 0 0 {name=Rser W=1.41 L=4 model=res_high_po_1p41 spiceprefix=X mult=1}
N 320 160 320 230 {}
N 300 260 260 260 {}
C {devices/lab_pin.sym} 260 260 0 0 {name=l13 sig_type=std_logic lab=vn}
N 320 290 320 370 {}
N 320 370 460 370 {}
N 460 370 580 370 {}
N 580 370 700 370 {}
C {sky130_fd_pr/diode.sym} 460 340 0 0 {name=Dclamp_p model=diode_pd2nw_05v5 area=4 perim=8 spiceprefix=X}
C {sky130_fd_pr/diode.sym} 580 400 0 0 {name=Dclamp_n model=diode_pw2nd_05v5 area=4 perim=8 spiceprefix=X}
N 460 310 460 290 {}
C {devices/lab_pin.sym} 460 290 1 0 {name=l14 sig_type=std_logic lab=vp}
N 580 430 580 450 {}
C {devices/lab_pin.sym} 580 450 3 0 {name=l15 sig_type=std_logic lab=vn}
C {devices/lab_pin.sym} 700 370 0 1 {name=l16 sig_type=std_logic lab=core}
