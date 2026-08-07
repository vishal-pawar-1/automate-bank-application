resource "aws_instance" "bank-ec2" {
    ami = "ami-01a00762f46d584a1"
    instance_type = "t3.medium"

    vpc_security_group_ids = [aws_security_group.bank_sg.id]
    key_name = aws_key_pair.bank-key.key_name

    root_block_device {
      volume_size = 20
      volume_type = "gp3"
    }

    user_data = templatefile("${path.module}/resource.sh", {
  gitlab_runner_token = var.gitlab_runner_token
})
    tags = {
        name = "bank-server1.0"
    }

}   
