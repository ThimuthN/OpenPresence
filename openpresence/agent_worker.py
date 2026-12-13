"""Explicit one-shot local task runner using only the paired capability."""
import argparse
import getpass
import os
import re
import sys

from .delegate_client import DelegateClient

MODELS = ('qwen3:0.6b', 'qwen3:1.7b', 'qwen3:4b')


def run_once(client, model='qwen3:4b', include_transcript=False):
    status = client.status()
    if not status.get('allow_local_worker'):
        raise RuntimeError('The owner has not enabled this local worker.')
    if include_transcript and not status.get('share_transcript'):
        raise RuntimeError('The owner has not shared the transcript.')
    assignment = status.get('assignment')
    if not assignment or assignment.get('completed') or not status.get('may_propose'):
        raise RuntimeError('No open assigned task. Ask the owner to assign or review a task.')
    if status.get('worker_busy'):
        raise RuntimeError('This paired agent is already drafting locally.')
    assignment_id = assignment.get('id','')
    if not isinstance(assignment_id,str) or not re.fullmatch(r'[0-9a-f]{24}',assignment_id):
        raise RuntimeError('Invalid task revision.')
    if model not in MODELS:
        raise RuntimeError('Select a supported local model.')
    result = client.run_assignment(assignment_id, model, include_transcript)
    if not result.get('accepted_for_review'):
        raise RuntimeError('The proposal was not accepted for review.')
    return result


def main():
    parser = argparse.ArgumentParser(description='Run one assigned task on the owner-approved local Ollama model. No automatic speaking.')
    parser.add_argument('--model', choices=MODELS, default='qwen3:4b')
    parser.add_argument('--port',type=int,default=int(os.getenv('OPENPRESENCE_PORT','8765')))
    parser.add_argument('--include-transcript',action='store_true',help='Include the recent transcript only if the owner shared it and participant permission exists.')
    args=parser.parse_args()
    token=os.getenv('OPENPRESENCE_DELEGATE_TOKEN') or getpass.getpass('Pairing token: ')
    client=None
    try:
        client=DelegateClient(token,args.port)
        run_once(client,args.model,args.include_transcript)
        print('Draft submitted for owner review. Nothing was spoken or sent to the meeting.')
    except (RuntimeError,ValueError) as exc:
        print(str(exc),file=sys.stderr)
        return 1
    except Exception:
        print('Could not complete the local task. Check pairing and app status before retrying.',file=sys.stderr)
        return 1
    finally:
        if client is not None:
            client.close()
    return 0


if __name__=='__main__':
    raise SystemExit(main())
