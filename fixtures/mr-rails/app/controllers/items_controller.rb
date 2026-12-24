class ItemsController < ApplicationController
  def index
    @items = Item.where("name like '%#{params[:q]}%'")
    render plain: @items.map(&:name).join(','), status: :ok
  end
end
