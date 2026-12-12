"""Replaceable training backend boundary."""


def train(ctx,out):
    backend = ctx.cfg['train'].get('backend','gsplat')
    if backend=='brush':
        from .brush import train as execute
    elif backend=='gsplat':
        from .gaussian import train as execute
    else:
        raise ValueError(f'Unknown Gaussian backend: {backend}')
    return execute(ctx,out)
