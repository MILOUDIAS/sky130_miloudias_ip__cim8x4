v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {1.8V-to-3.3V Level Shifter (ls_hv)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=a}
C {devices/opin.sym} -200 -40 0 0 {name=p2 lab=y}
C {devices/opin.sym} -200 0 0 0 {name=p3 lab=yb}
C {devices/iopin.sym} -200 40 0 0 {name=p4 lab=vpa}
C {devices/iopin.sym} -200 80 0 0 {name=p5 lab=vp}
C {devices/iopin.sym} -200 120 0 0 {name=p6 lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 100 110 0 0 {name=Mip L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 100 230 0 0 {name=Min L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 120 140 120 200 {}
N 80 110 60 110 {}
N 60 110 60 230 {}
N 60 230 80 230 {}
N 60 170 30 170 {}
C {devices/lab_pin.sym} 30 170 0 0 {name=l7 sig_type=std_logic lab=a}
N 120 170 170 170 {}
C {devices/lab_pin.sym} 170 170 0 1 {name=l8 sig_type=std_logic lab=ab}
N 120 80 120 60 {}
C {devices/lab_pin.sym} 120 60 1 0 {name=l9 sig_type=std_logic lab=vp}
N 120 260 120 280 {}
C {devices/lab_pin.sym} 120 280 3 0 {name=l10 sig_type=std_logic lab=vn}
N 120 110 180 110 {}
C {devices/lab_pin.sym} 180 110 0 1 {name=l11 sig_type=std_logic lab=vp}
N 120 230 180 230 {}
C {devices/lab_pin.sym} 180 230 0 1 {name=l12 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 420 100 0 0 {name=Mp1 L=1 W=0.42 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 720 100 0 1 {name=Mp2 L=1 W=0.42 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 420 240 0 0 {name=Mn1 L=0.5 W=2 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 720 240 0 1 {name=Mn2 L=0.5 W=2 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 440 70 440 40 {}
N 440 40 700 40 {}
N 700 40 700 70 {}
N 570 40 570 20 {}
C {devices/lab_pin.sym} 570 20 1 0 {name=l13 sig_type=std_logic lab=vpa}
N 440 270 440 300 {}
N 440 300 700 300 {}
N 700 300 700 270 {}
N 570 300 570 320 {}
C {devices/lab_pin.sym} 570 320 3 0 {name=l14 sig_type=std_logic lab=vn}
N 440 130 440 210 {}
N 700 130 700 210 {}
N 400 100 320 100 {}
N 320 100 320 170 {}
N 320 170 700 170 {}
N 740 100 840 100 {}
N 840 100 840 190 {}
N 840 190 440 190 {}
C {devices/lab_pin.sym} 440 145 0 0 {name=l15 sig_type=std_logic lab=yb}
C {devices/lab_pin.sym} 700 145 0 1 {name=l16 sig_type=std_logic lab=y}
N 400 240 360 240 {}
C {devices/lab_pin.sym} 360 240 0 0 {name=l17 sig_type=std_logic lab=a}
N 740 240 780 240 {}
C {devices/lab_pin.sym} 780 240 0 1 {name=l18 sig_type=std_logic lab=ab}
N 440 100 500 100 {}
C {devices/lab_pin.sym} 500 100 0 1 {name=l19 sig_type=std_logic lab=vpa}
N 700 100 640 100 {}
C {devices/lab_pin.sym} 640 100 0 0 {name=l20 sig_type=std_logic lab=vpa}
N 440 240 500 240 {}
C {devices/lab_pin.sym} 500 240 0 1 {name=l21 sig_type=std_logic lab=vn}
N 700 240 640 240 {}
C {devices/lab_pin.sym} 640 240 0 0 {name=l22 sig_type=std_logic lab=vn}
