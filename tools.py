from pathlib import Path
import shlex
import subprocess

from src.tool import tool
from pydantic import BaseModel, Field
from random import randint
from duckduckgo_search import DDGS
import requests


# Keep the terminal tool deliberately small: shell=False prevents shell
# metacharacters from being interpreted, and this allowlist prevents callers
# from launching arbitrary executables.
ALLOWED_TERMINAL_COMMANDS = {"date", "echo", "ls", "pwd"}

# Files written by Save Tool are confined to this directory, relative to the
# application's working directory.
SAVE_SANDBOX = (Path.cwd() / "saved_files").resolve()


class Terminal(BaseModel):
    cmd: str = Field(..., description="A command using one of: date, echo, ls, pwd.")


@tool('Terminal Tool', Terminal)
def terminal_tool(cmd):
    '''Run a restricted, non-shell command from the supported command list.'''
    try:
        args = shlex.split(cmd)
        if not args or args[0] not in ALLOWED_TERMINAL_COMMANDS:
            return f"Error: command must be one of: {', '.join(sorted(ALLOWED_TERMINAL_COMMANDS))}."
        process = subprocess.run(args, text=True, shell=False, capture_output=True, check=False)
    except (ValueError, OSError) as error:
        return f"Error: {error}"
    if process.returncode != 0:
        return process.stderr.strip()
    return process.stdout.strip()


class Weather(BaseModel):
    location: str = Field(..., description="The location for the weather.")


@tool('Weather Tool', Weather)
def weather_tool(location):
    '''This Tool is used to give weather for a location.'''
    return f"{location} is at {randint(20,40)} deg celsius"


class Random(BaseModel):
    pass


@tool('Random Number Tool', Random)
def random_gen_tool():
    '''This Tool is used to generate random numbers only.'''
    return f"Random Number: {randint(0,100)}"


class Save(BaseModel):
    file_path: str = Field(..., description='directory inside the saved_files sandbox; use . for its root.')
    filename: str = Field(..., description='a filename (not a path) inside the sandbox directory.')
    content: str = Field(..., description='the content that wanted to be saved.')


@tool("Save Tool", args_schema=Save)
def save_tool(file_path, filename, content) -> str:
    '''Save text only within the saved_files sandbox directory.'''
    try:
        relative_dir = Path(file_path)
        name = Path(filename)
        if relative_dir.is_absolute() or name.is_absolute() or name.name != filename or filename in {"", ".", ".."}:
            return "Error: provide a relative sandbox directory and a filename without path components."
        target_dir = (SAVE_SANDBOX / relative_dir).resolve()
        if not target_dir.is_relative_to(SAVE_SANDBOX):
            return "Error: requested path is outside the save sandbox."
        target_dir.mkdir(parents=True, exist_ok=True)
        target = (target_dir / filename).resolve()
        if not target.is_relative_to(SAVE_SANDBOX):
            return "Error: requested path is outside the save sandbox."
        target.write_text(content, encoding="utf-8")
    except (OSError, ValueError) as error:
        return f"Error: could not save file: {error}"
    return f"Saved {filename} in {target_dir} successfully."


class Search(BaseModel):
    query: str = Field(..., description="The query to be searched.")


@tool("Search Tool", args_schema=Search)
def search_tool(query: str):
    '''
    Searches for articles related to the given query using DDGS (DuckDuckGo Search) and returns the formatted results.
    '''
    ddgs = DDGS()
    results = ddgs.text(query, max_results=5)
    return '\n'.join([f"Title: {result['title']}\nContent: {result['body']}\nSource: {result['href']}" for result in results])
    #information=[]
    # for result in results:
    #     url=result['href']
    #     response=requests.get(f'https://r.jina.ai/{url}')
    #     information.append(response.text)
    # return '\n'.join(information)


class News(BaseModel):
    company_name: str = Field(..., description="The name of the company to fetch news updates for.", example=['NVIDIA'])
    num_articles: int = Field(..., description="The number of news articles to be returned.", example=[5])


@tool("News Tool", args_schema=News)
def news_tool(company_name: str, num_articles: int) -> str:
    '''
    Fetches news updates for the given company and returns the formatted results.
    '''
    import os
    api_key = os.environ.get('NEWS_API_KEY')
    try:
        url = f'https://newsapi.org/v2/everything?q={company_name}&apiKey={api_key}&pageSize={num_articles}'
        response = requests.get(url)
        data = response.json()
        articles = data['articles']
        formatted_results = ''
        for article in articles:
            formatted_results += f"{article['title']}\n{article['description']}\n\n"
        return formatted_results
    except Exception as err:
        return f"Error: {err}"
