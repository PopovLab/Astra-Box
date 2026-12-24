from zipfile import ZipFile
import zipfile

from returns.pipeline import is_successful
from returns.result import Failure

from astra_box import astra
from astra_box.run.task import Task
from astra_box.workspace.compat import WorkspaceAdapter

import traceback

def get_exception_traceback(e, num_frames=3):
    """
    Возвращает строку с информацией о последних num_frames фреймах
    в стеке вызовов, ведущем к исключению e.
    
    Если фреймов меньше, выводит все доступные.
    """
    # Получаем все фреймы трассировки (самый глубокий — последний)
    frames = traceback.extract_tb(e.__traceback__)
    print(len(frames))
    # Берём последние num_frames (или меньше)
    last_frames = frames[-num_frames:] if len(frames) >= num_frames else frames
    
    # Формируем строки для каждого фрейма
    lines = []
    for frame in last_frames:
        filename = frame.filename
        lineno = frame.lineno
        funcname = frame.name
        lines.append(f'  File "{filename}", line {lineno}, in {funcname}')
    
    # Возвращаем объединённую строку
    return "\n".join(lines)

def create_race_zip(work_space: WorkspaceAdapter, task: Task):
    print('create_race_zip')
    res = work_space.join_path(astra.RACE_ZIP)
    if is_successful(res): 
        zip_file= res.unwrap()
        try :
            prepare_task_zip(work_space, task, zip_file)
        except Exception as e :
            #res = Failure(f"{type(e).__name__} at line {e.__traceback__.tb_lineno} of {__file__}: \n{e}")
            # Получаем последние 3 фрейма трассировки
            trace_str = get_exception_traceback(e, num_frames=3)
            error_msg = f"{type(e).__name__}: {e}\nTraceback (most recent 3 calls):\n{trace_str}"
            res = Failure(error_msg)
    print(res)
    return res

        
def make_folders(zip: ZipFile):
    for key, folder in astra.data_folder.items():
        zip.mkdir(folder)

def model_dump_to_zip(zip, model, file_name):
    dump = model.model_dump_json(indent= 2)
    zip.writestr(file_name, dump)

def prepare_task_zip(work_space: WorkspaceAdapter, task: Task, zip_file):

    with ZipFile(zip_file, 'w', compression= zipfile.ZIP_DEFLATED, compresslevel = 2) as zip:
        zip.comment = bytes(task.title,'UTF-8')
        make_folders(zip)

        model_dump_to_zip(zip, model= task, file_name=astra.TASK_JSON)

        exp_model = None
        folder = work_space.folder('ExpModel')
        for name, folder_item in folder.generator(task.exp):
            exp_model = work_space.load_model(folder_item.path)
            zip.writestr(f"{astra.EXP_DIR}/{exp_model.name}", exp_model.text)  

        if exp_model is None:
            raise Exception(f"ExpModel {task.exp} not exists")

        equ_model = work_space.load_model(task.equ)
        zip.writestr(f"{astra.EQU_DIR}/{task.equ}", equ_model.text)            

        # новая версия v2
        if task.frtc is None: 
            raise Exception("FRTC is not exists")
        if task.spectrum is None: 
            raise Exception("Spectrum is not exists")

        frtc_model = work_space.load_model(task.frtc)
        frtc_model.bind(lambda base: model_dump_to_zip(zip, model= base, file_name=astra.FRTC_MODEL_JSON))
        frtc_nml = frtc_model.bind(lambda base: base.export_to_nml())

        res = work_space.load_model(task.spectrum)
        if is_successful(res):
            spectrum_model = res.unwrap()
            model_dump_to_zip(zip, model= spectrum_model, file_name=astra.SPECTRUM_MODEL_JSON)
            spm_nml = spectrum_model.export_to_nml()

            zip.writestr(astra.PARAMETERS_NML, f"{frtc_nml}\n{spm_nml}")
            print(spectrum_model)
            spectrum_data = work_space.load_spectrum_data(spectrum_model)
            spectrum_text = spectrum_data.bind(lambda base: spectrum_model.spectrum_data_to_text(base))
            if is_successful(spectrum_text):
                zip.writestr(astra.SPECTRUM_DAT, spectrum_text.unwrap())
            else:
                print(spectrum_text.failure())

        for key, item in work_space.folder_content('SbrModel').items():
            sbr_model = work_space.load_model(item.path)
            zip.writestr(f"{astra.SBR_DIR}/{sbr_model.name}", sbr_model.text)
