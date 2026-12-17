"""Lab 77: head office. Each round it sends the shared model to the branches, averages what comes back (FedAvg,
weighted by how many customers each branch trained on), and checks the result on customers no branch holds.
It prints exactly what it receives from each branch, so you can see that no customer records travel."""
from pathlib import Path

from flwr.app import ArrayRecord, ConfigRecord, Context, MetricRecord
from flwr.serverapp import Grid, ServerApp
from flwr.serverapp.strategy import FedAvg

from halcyon_fl.task import accuracy, network, read

app = ServerApp()


class WatchedFedAvg(FedAvg):
    def aggregate_train(self, server_round, replies):
        replies = list(replies)
        for reply in replies:
            arrays = reply.content["arrays"]
            sizes = {name: tuple(arr.shape) for name, arr in arrays.items()}
            total = sum(arr.numpy().nbytes for arr in arrays.values())
            print(f"round {server_round}: from node {reply.metadata.src_node_id}: {len(sizes)} arrays, {total} bytes, "
                  f"{int(reply.content['metrics']['num-examples'])} customers trained on, names {list(sizes)[:2]}...")
        return super().aggregate_train(server_round, replies)


@app.main()
def main(grid: Grid, context: Context) -> None:
    holdout = Path(context.run_config["data-dir"]) / "holdout.csv"

    def evaluate(server_round: int, arrays: ArrayRecord) -> MetricRecord:
        model = network()
        model.load_state_dict(arrays.to_torch_state_dict())
        acc = accuracy(model, *read(holdout))
        print(f"round {server_round}: shared model on 1,000 customers no branch holds: accuracy {acc:.1%}")
        return MetricRecord({"accuracy": acc})

    strategy = WatchedFedAvg(fraction_evaluate=0.0, min_train_nodes=3, min_available_nodes=3)
    strategy.start(grid=grid, initial_arrays=ArrayRecord(network().state_dict()),
                   train_config=ConfigRecord({"lr": context.run_config["learning-rate"]}),
                   num_rounds=context.run_config["num-server-rounds"], evaluate_fn=evaluate)
