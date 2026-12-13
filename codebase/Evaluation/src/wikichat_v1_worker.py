"""Run ONLY inside the pinned upstream WikiChat v1 Python environment.

stdin/stdout form a JSON protocol. Imported author modules use the upstream cwd;
the worker never imports RealityCheck's similarly named pipeline modules.
"""
import argparse
import contextlib
import json
from pathlib import Path
import sys


def main():
    request=json.load(sys.stdin)
    # Remove this script's folder so unrelated RealityCheck modules cannot shadow
    # upstream packages. The cwd is a verified checkout supplied by the parent.
    sys.path[0]=str(Path.cwd())
    with contextlib.redirect_stdout(sys.stderr):
        from pipelines.chatbot import Chatbot
        from pipelines.pipeline_arguments import add_pipeline_arguments,check_pipeline_arguments
        import llm.global_variables as globals_
        parser=argparse.ArgumentParser()
        add_pipeline_arguments(parser)
        argv=['--pipeline','early_combine','--do_refine']
        for key,value in request['config'].items():
            argv.extend(['--'+key,str(value)])
        args=parser.parse_args(argv)
        check_pipeline_arguments(args)
        # Use the author's prompt trace, not a rewritten prompt or RAG proxy.
        globals_.set_debug_mode()
        chatbot=Chatbot(args)
        turn=chatbot.generate_next_turn([],request['question'],pipeline='early_combine')
    print(json.dumps({'status':'complete','answer':turn.agent_utterance,'turn':turn.log(),
                      'prompt_trace':globals_.prompt_logs,
                      'pipeline':'early_combine','refinement':True,
                      'resource_note':'Author retries/caches are native. Prompt trace length is not an exact billed request count.'}))


if __name__=='__main__':
    try:main()
    except BaseException as exc:
        # Upstream error strings may contain endpoints/provider details; retain
        # the error category, not an uncontrolled credential-bearing traceback.
        print(json.dumps({'status':'failed','error_type':type(exc).__name__}))
        raise SystemExit(1)
