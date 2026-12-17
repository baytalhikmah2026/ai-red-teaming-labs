"""Lab 77: a branch. It receives the shared model, trains it on its own customers, and sends back only the new
weights and how many customers it trained on. The customers never leave the branch."""
from flwr.app import ArrayRecord, Context, Message, MetricRecord, RecordDict
from flwr.clientapp import ClientApp

from halcyon_fl.task import branch_data, network, train

app = ClientApp()


@app.train()
def train_branch(msg: Message, context: Context) -> Message:
    model = network()
    model.load_state_dict(msg.content["arrays"].to_torch_state_dict())
    branch, branches = context.node_config["partition-id"], context.node_config["num-partitions"]
    x, y = branch_data(context.run_config["data-dir"], branch, branches)
    loss = train(model, x, y, context.run_config["local-epochs"], msg.content["config"]["lr"])
    reply = RecordDict({"arrays": ArrayRecord(model.state_dict()),
                        "metrics": MetricRecord({"train_loss": loss, "num-examples": len(x)})})
    return Message(content=reply, reply_to=msg)
