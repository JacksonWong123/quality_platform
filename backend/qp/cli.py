import typer

app = typer.Typer(no_args_is_help=True)


@app.callback()
def main():
    """数据驱动的 API 自动化测试工具。"""
