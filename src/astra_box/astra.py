"""Знание о программе ASTRA (фортрановский бинарник, который мы запускаем).

Здесь весь контракт с ASTRA: раскладка результатов и входов, имя скрипта
запуска и его опции, бинарники/сборка, платформа, имена файлов обмена и
правила очистки профиля. Импортируется из ``models``, ``engine``,
``race_zip`` и ``gui``.
"""

from pydantic import BaseModel, Field

# --- раскладка результатов (относительно профиля {home}/{profile}) ---------

DATA_DIR = 'dat'
LHCD_DIR = 'lhcd'

basic_folder = {
    'DATA'         : f"{DATA_DIR}/",
    'RADIAL_DATA'  : f"{DATA_DIR}/XData/"
}

data_folder = {
    'DATA'         : f"{DATA_DIR}/",
    'RADIAL_DATA'  : f"{DATA_DIR}/XData/",
    'DIFFUSION'    : f'{LHCD_DIR}/diffusion/',
    'MAXWELL'      : f'{LHCD_DIR}/maxwell/',
    'F_DERIVATIVE' : f'{LHCD_DIR}/f_derivative/',
    'MAXWELL_fij0' : f'{LHCD_DIR}/maxwell_fij0/',
    'FP_2D'        : f'{LHCD_DIR}/fp_2d/',
    'DISTRIBUTION' : f'{LHCD_DIR}/distribution/',
    'TRAJECTROY'   : f'{LHCD_DIR}/traj/',
    'TRAJ_POS'     : f'{LHCD_DIR}/traj/pos/',
    'TRAJ_NEG'     : f'{LHCD_DIR}/traj/neg/',
    'POWER_POS'    : f'{LHCD_DIR}/lhcd_power/pos/',
    'POWER_NEG'    : f'{LHCD_DIR}/lhcd_power/neg/',
    'DC'           : f'{LHCD_DIR}/driven_current/',
    'lhcd_out'     : f'{LHCD_DIR}/out/',
    'EQUILIBRIUM'  : f'{LHCD_DIR}/plasma/',
    'lhcd'         : f'{LHCD_DIR}/'
}

# --- входные папки и файлы, которые читает ASTRA/FRTC -----------------------

EXP_DIR = 'exp'
EQU_DIR = 'equ'
SBR_DIR = 'sbr'

PARAMETERS_NML = f'{LHCD_DIR}/parameters.nml'
SPECTRUM_DAT = f'{LHCD_DIR}/spectrum.dat'
FULL_SPECTRUM_DAT = f'{LHCD_DIR}/full_spectrum.dat'
SPECTRUM_POS_DAT = f'{LHCD_DIR}/spectrum_pos.dat'
SPECTRUM_NEG_DAT = f'{LHCD_DIR}/spectrum_neg.dat'

# --- результаты, которые читает просмотрщик (см. также data_folder) --------

LHCD_TIME_DAT = f'{LHCD_DIR}/lhcd_time.dat'
DRIVEN_CURRENT_TIME_DAT = f'{LHCD_DIR}/drivencurrent_time.dat'
DC_RESULT_DAT = f'{LHCD_DIR}/dc_result.dat'
LCMS_DAT = f'{LHCD_DIR}/out/lcms.dat'
RAY_TRACING_DAT = f'{LHCD_DIR}/ray_tracing.dat'  # остаток удалённого RT-стека

# --- запуск ASTRA -----------------------------------------------------------

RUN_SCRIPT = 'run_astra.sh'            # лежит в {astra_home}, запускается через bash
RUN_OPTION_PAUSE = 'pause'
RUN_OPTION_TIMEOUT = 'timeout'
RUN_OPTION_NO_PAUSE = 'no_pause'
RUN_OPTIONS = (RUN_OPTION_PAUSE, RUN_OPTION_TIMEOUT, RUN_OPTION_NO_PAUSE)
DEFAULT_RUN_OPTION = RUN_OPTION_NO_PAUSE
ASTRA_EXE = '.exe/astra'               # относительно профиля {home}/{profile}

# --- сборка / платформа ----------------------------------------------------

PLATFORM = 'Intel-oneAPI'
COMPILER = 'ifort'
ENV_SETUP = '~/intel/oneapi/setvars.sh'
BUILD_SCRIPT = 'Astra/.exe/Checklbu'   # компилирует sbr/ в порядке имени

# --- наши файлы обмена и архива --------------------------------------------

RACE_ZIP = 'race_data.zip'
TASK_JSON = 'task.json'
TASK_LIST_JSON = 'task_list.json'
KERNEL_LOG = 'kernel.log'
FRTC_MODEL_JSON = 'frtc_model.json'
SPECTRUM_MODEL_JSON = 'spectrum_model.json'

# --- очистка профиля перед запуском ----------------------------------------

PROFILE_CLEAR_GLOB = '{v*,*.*}'        # добавляется к каждой папке data_folder
MOD_GLOB = '*.mod'
SBR_F90_GLOB = f'{SBR_DIR}/*.f90'


class AstraProfile(BaseModel):
    type:str    = Field(default='WSL')
    name:str    = Field(default='Astra-6 a4')
    home:str    = Field(default='/home/linux_user/ASTRA-6')
    profile:str = Field(default='a4')
    dest:str    = Field(default='\\\\wsl$\\Ubuntu-20.04\\home\\linux_user\\ASTRA-6')

    data: list[str]


class ProfileList(BaseModel):
    profiles:list[AstraProfile]
