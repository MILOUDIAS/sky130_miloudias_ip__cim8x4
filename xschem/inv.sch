v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Inverter (inv)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=a}
C {devices/opin.sym} -200 -40 0 0 {name=p2 lab=y}
C {devices/iopin.sym} -200 0 0 0 {name=p3 lab=vp}
C {devices/iopin.sym} -200 40 0 0 {name=p4 lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 100 0 0 0 {name=M1p L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 100 120 0 0 {name=M1n L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 120 30 120 90 {}
N 80 0 60 0 {}
N 60 0 60 120 {}
N 60 120 80 120 {}
N 60 60 30 60 {}
C {devices/lab_pin.sym} 30 60 0 0 {name=l5 sig_type=std_logic lab=a}
N 120 60 170 60 {}
C {devices/lab_pin.sym} 170 60 0 1 {name=l6 sig_type=std_logic lab=y}
N 120 -30 120 -50 {}
C {devices/lab_pin.sym} 120 -50 1 0 {name=l7 sig_type=std_logic lab=vp}
N 120 150 120 170 {}
C {devices/lab_pin.sym} 120 170 3 0 {name=l8 sig_type=std_logic lab=vn}
N 120 0 180 0 {}
C {devices/lab_pin.sym} 180 0 0 1 {name=l9 sig_type=std_logic lab=vp}
N 120 120 180 120 {}
C {devices/lab_pin.sym} 180 120 0 1 {name=l10 sig_type=std_logic lab=vn}
