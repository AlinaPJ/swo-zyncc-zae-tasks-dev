# %% [markdown]
# # Generate allocation UI reports
#
# Run all reports related to allocation UI

# %%
INPUT = ['consumptions']
OUTPUT = ['generate_reports']


# %%
def run(*args):
    return {'generate_reports': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
