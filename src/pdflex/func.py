import os
from argparse import ArgumentParser
from typing import Optional
import pymupdf

from .cons import IFORMATS_DOC,IFORMATS_IMG,OFORMATS_IMG


def create_parser() -> ArgumentParser:
    """创建并配置参数解析器"""
    parser = ArgumentParser(
        prog='pdftool',     # 设置你想要的程序名
        description='PDF工具, 可以对PDF文件进行拆分、合并和转换格式.'
        )
    
    # 必需参数组
    required = parser.add_argument_group('输入输出')
    required.add_argument(
        'input', 
        nargs='?',
        help='输入文档或目录路径'
    )
    required.add_argument(
        '-o', '--output',
        required=False,     # 根据操作类型可能变为必需
        help='输出文档或目录路径'
    )

    # 操作模式组 (互斥)
    mode_group = parser.add_mutually_exclusive_group(required=False)
    mode_group.add_argument(
        '-s', '--split', 
        action='store_true',
        help='拆分PDF文档'
    )
    mode_group.add_argument(
        '-m', '--merge', 
        action='store_true',
        help='合并多个文档'
    )
    mode_group.add_argument(
        '-c', '--convert', 
        action='store_true',
        help='转换文件格式'
    )

    # 选项参数组
    options = parser.add_argument_group('处理选项')
    options.add_argument(
        '-p', '--page_count', 
        type=int, 
        default=1,
        help='拆分时每个子文档的页数 (默认: 1)'
    )
    options.add_argument(
        '-f', '--src_type',
        help=f'输入文件类型. 文档类型:{','.join(IFORMATS_DOC)}; 图片类型:{','.join(IFORMATS_IMG)}.'
    )
    options.add_argument(
        '-t', '--dst_type',
        help=f'输出文件类型. 文档类型:pdf; 图片类型:{','.join(OFORMATS_IMG)}.'
    )
    
    return parser


def get_file_type(filename: Optional[str]) -> str:
    """
    通过文件的扩展名获取文件类型

    参数：
        filename: 文件名或文件路径

    返回值：
        文件类型字符串
    """
    filename = filename if filename else ''
    file_ext = os.path.splitext(filename)[1].lower()
    file_type = file_ext[1:] if len(file_ext) > 1 else ''
    return file_type


def merge_pixmap(pixmap_list: list[pymupdf.Pixmap]) -> pymupdf.Pixmap:
    """
    合并 Pixmap 图像列表为单一 Pixmap 图像

    参数：
        pixmap_list: 需要合并的 Pixmap 图像列表

    返回值：
    合并后的 Pixmap 图像
    """
    if not pixmap_list:
        return None

    tar_pix_width = max([x.width for x in pixmap_list])
    tar_pix_height = sum([x.height for x in pixmap_list])

    # create target pixmap
    tar_pix = pymupdf.Pixmap(pixmap_list[0].colorspace, (0,0,tar_pix_width,tar_pix_height), pixmap_list[0].alpha)

    pos_y = 0
    # now fill target with src_pixs
    for pix in pixmap_list:
        pix.set_origin(0, pos_y)
        pos_y += pix.height
        # copy input to new loc
        tar_pix.copy(pix, pix.irect)

    return tar_pix


def split_pdf(input_path: str, output_path: Optional[str], page_count: int = 1, src_type: Optional[str] = None, dst_type: Optional[str] = None) -> None:
    """
    拆分文件到指定目录

    参数：
        input_path: 输入文件
        output_path: 输出目录
        page_count: 拆分页数
        src_type: 输入文件类型
        dst_type: 输出文件类型

    
    返回值：
        无
    """
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f'拆分文件发生错误, 没有指定有效的输入文件.')
    
    # 如果 src_type 不为空则将其转换为小写字母形式；否则通过文件扩展名获取文件类型
    src_type = src_type.lower() if src_type else get_file_type(input_path)
    if src_type not in IFORMATS_DOC:
        raise ValueError(f'拆分文件发生错误, 不支持的输入类型 {src_type}.')

    # 如果 dst_type 不为空则将其转换为小写字母形式；否则将其设为默认值 'pdf'
    dst_type = dst_type.lower() if dst_type else 'pdf'
    if dst_type != 'pdf' and dst_type not in OFORMATS_IMG:
        raise ValueError(f'拆分文件发生错误, 不支持的输出类型 {dst_type}.')

    try:
        with pymupdf.open(input_path, filetype=src_type) as in_doc:
            pass
    except Exception as e:
        # 捕获所有类型的异常
        raise ValueError(f'拆分文件发生错误 {type(e).__name__}: {e}')

    # 通过 splitext 将路径拆分为 (root, ext)
    dst_dir = os.path.splitext(os.path.basename(input_path))[0]+'-split'
    # 如果 output_path 非空则保留其原值；否则赋值为 dst_dir
    output_path = output_path or dst_dir

    # 创建输出目录，如果存在则跳过
    os.makedirs(output_path, exist_ok=True)

    in_doc = pymupdf.open(input_path, filetype=src_type)
    if not in_doc.is_pdf and src_type in IFORMATS_DOC:
        in_doc.close()
        in_doc = pymupdf.open()
        in_doc.insert_file(input_path)
    
    # 获取要拆分文件的总页数
    total_pages = in_doc.page_count

    # 按指定的页数拆分为单独的文件
    page_count = page_count if page_count > 0 else 1
    if total_pages <= page_count:
        print(f'文档"{input_path}"共{total_pages}页, 无需拆分.')
        # 关闭源文件
        in_doc.close()
        return
    
    for i in range(0,total_pages,page_count):
        # 拆分文件的结束页
        last_page = min(i+page_count,total_pages)-1
        # 构建输出文件名
        ofile_path = os.path.join(output_path, f'{output_path}{i//page_count:04d}-{i+1}_{last_page+1}.{dst_type}')

        if dst_type == 'pdf':
            # 创建一个新的 PDF 文件
            out_pdf = pymupdf.open()
            # 将拆分页添加到新的 PDF 文件中
            out_pdf.insert_pdf(in_doc, from_page=i, to_page=last_page)
            # 保存新的 PDF 文件
            out_pdf.save(ofile_path)
            out_pdf.close()
        elif dst_type in OFORMATS_IMG:
            src_pixs = []
            zoom_x = 2.0
            zoom_y = 2.0
            mat = pymupdf.Matrix(zoom_x, zoom_y)

            for j in range(i,min(i+page_count,total_pages)):
                # 使用 PixMap 将页面转换为图像
                src_pixs.append(in_doc[j].get_pixmap(matrix=mat))
            
            tar_pix = merge_pixmap(src_pixs)

            # 保存图像
            tar_pix.save(ofile_path,output=dst_type)

    # 关闭源文件
    in_doc.close()
    return


def merge_pdf(input_path: str, output_path: str, dst_type: Optional[str] = None) -> None:
    """
    合并文件

    参数：
        input_path: 输入目录
        output_path: 输出文件
        dst_type: 输出文件类型

    返回值：
        无
    """
    if not os.path.isdir(input_path):
        raise FileNotFoundError(f'合并文件发生错误, 没有指定有效的输入目录.')

    # 如果 dst_type 不为空则将其转换为小写字母形式；否则通过文件扩展名获取文件类型
    dst_type = dst_type.lower() if dst_type else get_file_type(output_path)
    dst_type = dst_type if dst_type else 'pdf'
    if dst_type != 'pdf' and dst_type not in OFORMATS_IMG:
        raise ValueError(f'合并文件发生错误, 不支持的输出类型 {dst_type}.')

    dir_name = os.path.basename(input_path.rstrip('/\\'))
    output_path = output_path if output_path else f'{dir_name}-merge.{dst_type}'

    if os.path.exists(output_path):
        raise FileExistsError(f'合并文件发生错误, 文件"{os.path.abspath(output_path)}"已存在, 请重新指定输出文件名.')

    pdf_merger = pymupdf.open()
    count = 0
    files = sorted(os.listdir(input_path))
    if len(files) < 1:
        raise FileNotFoundError(f'合并文件发生错误, 输入目录为空.')

    for file_name in files:
        ipath = os.path.join(input_path, file_name)
        src_type = get_file_type(file_name)
        if src_type in IFORMATS_DOC or src_type in IFORMATS_IMG:
            pdf_merger.insert_file(ipath)
            count += 1
        else:
            print(f'合并文件发生错误, 不支持的输入文件"{ipath}".')

    if dst_type == 'pdf':
        # 保存合并后的 PDF 文件
        pdf_merger.save(output_path)
        pdf_merger.close()
    elif dst_type in OFORMATS_IMG:
        src_pixs = []
        zoom_x = 2.0
        zoom_y = 2.0
        mat = pymupdf.Matrix(zoom_x, zoom_y)

        for page in pdf_merger:
            # 使用 PixMap 将页面转换为图像
            src_pixs.append(page.get_pixmap(matrix=mat))
        
        tar_pix = merge_pixmap(src_pixs)
        # 保存图像
        tar_pix.save(output_path,output=dst_type)

    print(f'输入目录共有文件{len(files)}个, 已合并{count}个, 合并失败{len(files)-count}个.')
    return


def convert_format(input_path: str, output_path: Optional[str] = None, src_type: Optional[str] = None, dst_type: Optional[str] = None) -> None:
    """
    转换文件类型

    参数：
        input_path: 输入文件
        output_path: 输出文件
        src_type: 输入文件类型
        dst_type: 输出文件类型

    返回值：
        无
    """
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f'转换文件发生错误, 没有指定有效的输入文件.')

    # 如果 src_type 不为空则将其转换为小写字母形式；否则通过文件扩展名获取文件类型
    src_type = src_type.lower() if src_type else get_file_type(input_path)
    if src_type not in IFORMATS_DOC and src_type not in IFORMATS_IMG:
        raise ValueError(f'转换文件发生错误, 不支持的输入类型 {src_type}.')

    # 如果 dst_type 不为空则将其转换为小写字母形式；否则通过文件扩展名获取文件类型
    dst_type = dst_type.lower() if dst_type else get_file_type(output_path)
    dst_type = dst_type if dst_type else 'pdf'
    if dst_type != 'pdf' and dst_type not in OFORMATS_IMG:
        raise ValueError(f'转换文件发生错误, 不支持的输出类型 {dst_type}.')

    try:
        with pymupdf.open(input_path, filetype=src_type) as in_doc:
            pass
    except Exception as e:
        # 捕获所有类型的异常
        raise ValueError(f'转换文件发生错误, {type(e).__name__}, {e}.')

    file_name = os.path.splitext(os.path.basename(input_path))[0]
    output_path = output_path if output_path else f'{file_name}.{dst_type}'

    if os.path.exists(output_path):
        raise FileExistsError(f'转换文件发生错误, 文件"{os.path.abspath(output_path)}"已存在, 请重新指定输出文件名.')

    if src_type == dst_type:
        print(f'输入输出格式相同, 不需要转换.')
        return

    if dst_type == 'pdf':
        in_doc = pymupdf.open()
        in_doc.insert_file(input_path)
        in_doc.save(output_path)
        in_doc.close()

    elif dst_type in OFORMATS_IMG:
        if src_type in IFORMATS_DOC:
            src_pixs = []
            zoom_x = 2.0
            zoom_y = 2.0
            mat = pymupdf.Matrix(zoom_x, zoom_y)

            in_doc = pymupdf.open(input_path)
            for page in in_doc:
                # 使用 PixMap 将页面转换为图像
                src_pixs.append(page.get_pixmap(matrix=mat))
            
            tar_pix = merge_pixmap(src_pixs)
            # 保存图像
            tar_pix.save(output_path, output=dst_type)
            in_doc.close()
        elif src_type in IFORMATS_IMG:
            pix = pymupdf.Pixmap(input_path)
            pix.save(output_path, output=dst_type)

    return