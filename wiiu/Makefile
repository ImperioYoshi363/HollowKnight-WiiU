#-------------------------------------------------------------------------------
# Hollow Knight (motor HK3DS) para Wii U: el motor de ../hk3ds/source mas la capa de source/ e include/. Plantilla de wut.
# Compilar: make -j8 -C wiiu P720=1      (devkitPro con wut; en Windows, en la consola de devkitPro)
#-------------------------------------------------------------------------------
.SUFFIXES:

ifeq ($(strip $(DEVKITPRO)),)
$(error "Please set DEVKITPRO in your environment. export DEVKITPRO=<path to>/devkitpro")
endif

TOPDIR ?= $(CURDIR)

APP_NAME	:= Hollow Knight
APP_SHORTNAME	:= Hollow Knight
APP_AUTHOR	:= HK3DS
# icono y pantallas de carga, si estan: son arte del juego y no van en el repositorio (el programa los hace con la copia de cada uno)
ifneq ($(wildcard $(TOPDIR)/meta/icon.png),)
APP_ICON	:= $(TOPDIR)/meta/icon.png
APP_TV_SPLASH	:= $(TOPDIR)/meta/splash_tv.png
APP_DRC_SPLASH	:= $(TOPDIR)/meta/splash_drc.png
endif

# wut_rules lee estos datos al incluirse: lo propio de la version 720p tiene que ir antes
ifneq ($(and $(filter 1,$(P720)),$(wildcard $(TOPDIR)/meta/720/icon.png)),)
APP_ICON	:= $(TOPDIR)/meta/720/icon.png
APP_TV_SPLASH	:= $(TOPDIR)/meta/720/splash_tv.png
APP_DRC_SPLASH	:= $(TOPDIR)/meta/720/splash_drc.png
endif

include $(DEVKITPRO)/wut/share/wut_rules

TARGET		:=	hollowknight
BUILD		:=	build
# make GUION=1: version de prueba que ademas toma los botones de guion.txt
ifeq ($(GUION),1)
TARGET		:=	hollowknight_guion
BUILD		:=	build_guion
endif
# make P720=1: la version a 720p, la que usa el programa de Windows (hollowknight720.rpx)
ifeq ($(P720),1)
TARGET		:=	hollowknight720
BUILD		:=	build_720
endif
ifeq ($(RASTRO),1)
TARGET		:=	hollowknight_rastro
BUILD		:=	build_rastro
endif
MOTOR		:=	../hk3ds/source
SOURCES		:=	source $(MOTOR)
DATA		:=
INCLUDES	:=	include $(MOTOR)
CONTENT		:=

CFLAGS	:=	-g -Wall -O2 -ffunction-sections -fno-strict-aliasing $(MACHDEP)
CFLAGS	+=	$(INCLUDE) -D__WIIU__ -D__WUT__ -DHK_720
CFLAGS	+=	-Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable -Wno-misleading-indentation
ifeq ($(GUION),1)
CFLAGS	+=	-DGUION
endif
ifeq ($(RASTRO),1)
CFLAGS	+=	-DRASTRO
endif
CXXFLAGS	:= $(CFLAGS)
ASFLAGS	:=	-g $(ARCH)
LDFLAGS	=	-g $(ARCH) $(RPXSPECS) -Wl,-Map,$(notdir $*.map)

LIBS	:=	-lwut -lm
LIBDIRS	:=	$(PORTLIBS) $(WUT_ROOT)

ifneq ($(BUILD),$(notdir $(CURDIR)))

export OUTPUT	:=	$(CURDIR)/$(TARGET)
export TOPDIR	:=	$(CURDIR)
export VPATH	:=	$(foreach dir,$(SOURCES),$(CURDIR)/$(dir)) \
			$(foreach dir,$(DATA),$(CURDIR)/$(dir))
export DEPSDIR	:=	$(CURDIR)/$(BUILD)

# heaps.c reparte la memoria de la 3DS: aqui no hace falta
export CMOTOR	:=	$(filter-out heaps.c,$(notdir $(wildcard $(MOTOR)/*.c)))
CFILES		:=	$(notdir $(wildcard source/*.c)) $(CMOTOR)
CPPFILES	:=	$(foreach dir,$(SOURCES),$(notdir $(wildcard $(dir)/*.cpp)))
SFILES		:=	$(foreach dir,$(SOURCES),$(notdir $(wildcard $(dir)/*.s)))
BINFILES	:=	$(foreach dir,$(DATA),$(notdir $(wildcard $(dir)/*.*)))

ifeq ($(strip $(CPPFILES)),)
	export LD	:=	$(CC)
else
	export LD	:=	$(CXX)
endif

export OFILES_BIN	:=	$(addsuffix .o,$(BINFILES))
export OFILES_SRC	:=	$(CPPFILES:.cpp=.o) $(CFILES:.c=.o) $(SFILES:.s=.o)
export OFILES		:=	$(OFILES_BIN) $(OFILES_SRC)
export HFILES_BIN	:=	$(addsuffix .h,$(subst .,_,$(BINFILES)))

export INCLUDE	:=	$(foreach dir,$(INCLUDES),-I$(CURDIR)/$(dir)) \
			$(foreach dir,$(LIBDIRS),-I$(dir)/include) \
			-I$(CURDIR)/$(BUILD)

export LIBPATHS	:=	$(foreach dir,$(LIBDIRS),-L$(dir)/lib)

.PHONY: $(BUILD) clean all

all: $(BUILD)

$(BUILD):
	@$(shell [ ! -d $(BUILD) ] && mkdir -p $(BUILD))
	@$(MAKE) --no-print-directory -C $(BUILD) -f $(CURDIR)/Makefile

clean:
	@echo clean ...
	@rm -fr $(BUILD) $(TARGET).wuhb $(TARGET).rpx $(TARGET).elf

else
.PHONY:	all

DEPENDS	:=	$(OFILES:.o=.d)

all	:	$(OUTPUT).wuhb

$(OUTPUT).wuhb	:	$(OUTPUT).rpx
$(OUTPUT).rpx	:	$(OUTPUT).elf
$(OUTPUT).elf	:	$(OFILES)

$(OFILES_SRC)	: $(HFILES_BIN)

# el motor abre los archivos con hk_fopen (parches de datos: patch.c) y su main() lo llama plataforma.c
$(CMOTOR:.c=.o)	: CFLAGS += -include hkfile.h $(if $(filter 1,$(RASTRO)),-finstrument-functions)
main.o	: CFLAGS += -Dmain=hk_main

-include $(DEPENDS)

endif
